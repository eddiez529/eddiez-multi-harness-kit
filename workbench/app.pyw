from __future__ import annotations

import difflib
import json
import os
import threading
import tkinter as tk
from datetime import datetime, timedelta, timezone
from pathlib import Path
from queue import Empty, Queue
from tkinter import filedialog, messagebox, ttk

from core import (
    REPO, packages, production_preview, opencode_preview, claude_preview, dsh_preview, STATE, Rehearsal, atomic_write, clean_path, codegraph_evidence,
    instances, instruction_sources, local_skills, mcp_inventory, read, read_source,
    reference_catalog, instruction_preview, render_server, servers,
)
import rule_review


class Workbench(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("跨 Harness 工作台")
        self.geometry("1080x740")
        self.minsize(840, 620)
        self.configure(background="#eaf0f5")
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#eaf0f5")
        style.configure("TLabel", background="#eaf0f5", foreground="#20344d", font=("Microsoft YaHei UI", 10))
        style.configure("Title.TLabel", font=("Microsoft YaHei UI", 20, "bold"))
        style.configure("TButton", padding=(10, 6))
        style.configure("TNotebook.Tab", padding=(17, 8), font=("Microsoft YaHei UI", 10))
        self.targets = instances()
        self.target = tk.StringVar(value=self.targets[0].title)
        self.status = tk.StringVar(value="演练模式 · 应用只修改本机演练副本")
        self.plan = None
        self.review_kind = tk.StringVar(value="Skill")
        self.source = tk.StringVar()
        self.source_results = Queue()
        self.rule_scan_results = Queue()
        self.rule_scan_running = False
        self.source_files = []
        self.inspected_source = None
        self.shared_draft = None
        self.mcp_draft = None
        self.skill_sessions = {}
        self.skill_cells = {}
        self.exclusive_instance = tk.StringVar(value=self.targets[0].name)
        self.reference_scope = tk.IntVar(value=0)
        self.reference_choice = tk.StringVar()
        self.reference_path = tk.StringVar()
        shell = ttk.Frame(self, padding=22)
        shell.pack(fill="both", expand=True)
        header = ttk.Frame(shell)
        header.pack(fill="x", pady=(0, 14))
        ttk.Label(header, text="跨 Harness 工作台", style="Title.TLabel").pack(side="left")
        box = ttk.Combobox(header, state="readonly", values=[i.title for i in self.targets],
                           textvariable=self.target, width=22)
        box.pack(side="right")
        box.bind("<<ComboboxSelected>>", self.refresh)
        self.tabs = ttk.Notebook(shell)
        self.tabs.pack(fill="both", expand=True)
        self.pages = {}
        for tab in ("实例", "指令", "Skills", "MCP", "引入审查", "规则审查"):
            page = ttk.Frame(self.tabs, padding=14)
            self.tabs.add(page, text=tab)
            self.pages[tab] = page
        self.build_pages()
        ttk.Label(shell, textvariable=self.status, wraplength=960).pack(anchor="w", pady=(12, 0))
        self.refresh()
        self.after(1000, self.periodic_rule_scan)

    def text_area(self, page, *, height=12):
        frame = ttk.Frame(page)
        frame.pack(fill="both", expand=True, pady=6)
        box = tk.Text(frame, wrap="word", height=height, font=("Microsoft YaHei UI", 10),
                      padx=10, pady=8, background="#ffffff", foreground="#172b43",
                      relief="flat", undo=True)
        bar = ttk.Scrollbar(frame, command=box.yview)
        box.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        box.pack(fill="both", expand=True)
        return box

    def set_text(self, widget, text):
        widget.delete("1.0", "end")
        widget.insert("1.0", text)

    def toolbar(self, page, choices):
        frame = ttk.Frame(page)
        frame.pack(fill="x", pady=(2, 8))
        for label, action in choices:
            ttk.Button(frame, text=label, command=lambda fn=action: self.attempt(fn)).pack(side="left", padx=(0, 7))
        return frame

    def attempt(self, action):
        try:
            action()
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            messagebox.showerror("操作未完成", str(exc), parent=self)

    def build_pages(self):
        page = self.pages["实例"]
        ttk.Label(page, text="点击实例查看实际目标路径和演练状态").pack(anchor="w")
        self.toolbar(page, [(i.title, lambda i=i: self.select(i)) for i in self.targets])
        self.details = self.text_area(page)
        self.evidence_bar = self.toolbar(page, [("查看 CodeGraph 验收回执", self.show_codegraph_receipt)])

        page = self.pages["指令"]
        instruction_tabs = ttk.Notebook(page)
        instruction_tabs.pack(fill="both", expand=True)
        page = ttk.Frame(instruction_tabs, padding=8)
        reference_page = ttk.Frame(instruction_tabs, padding=8)
        instruction_tabs.add(page, text="入口正文")
        instruction_tabs.add(reference_page, text="Reference")
        ttk.Label(page, text="公开共用草稿 · 仅此栏可跨实例保留").pack(anchor="w")
        self.shared = self.text_area(page, height=5)
        selector = ttk.Frame(page)
        selector.pack(fill="x", pady=(6, 0))
        ttk.Label(selector, text="宿主片段 · 预览时加入章程与适用补充").pack(side="left")
        for instance in self.targets:
            ttk.Radiobutton(selector, text=instance.title, variable=self.target, value=instance.title,
                            command=self.refresh).pack(side="left", padx=(14, 0))
        self.instructions = self.text_area(page)
        self.toolbar(page, [("查看现役入口", self.show_live_instruction),
                            ("保留共用草稿", self.remember_shared),
                            ("预览演练", self.preview_instructions), ("应用预览", self.apply)])

        row = ttk.Frame(reference_page)
        row.pack(fill="x")
        for scope, label in enumerate(("共用 Reference", "当前实例专有 Reference")):
            ttk.Radiobutton(row, text=label, value=scope, variable=self.reference_scope,
                            command=lambda: self.attempt(self.refresh_reference_choices)).pack(side="left", padx=(0, 12))
        self.reference_picker = ttk.Combobox(reference_page, state="readonly", textvariable=self.reference_choice)
        self.reference_picker.pack(fill="x", pady=6)
        self.reference_picker.bind("<<ComboboxSelected>>", lambda _: self.attempt(self.show_reference))
        ttk.Label(reference_page, textvariable=self.reference_path, wraplength=780).pack(anchor="w")
        self.reference_view = self.text_area(reference_page)
        self.toolbar(reference_page, [("查看总索引", lambda: self.show_document(REPO / "references/INDEX.md"))])

        page = self.pages["Skills"]
        ttk.Label(page, text="通用 Skill · 至少两个实例已启用").pack(anchor="w")
        self.toolbar(page, [("预览矩阵变更", self.preview_skills), ("应用预览", self.apply),
                            ("全部演练分发项", self.show_all_skill_options),
                            ("现役计划（只读）", self.preview_production),
                            ("OpenCode 只读预览", self.preview_opencode),
                            ("Claude Code 只读预览", self.preview_claude),
                            ("DSH 只读预览", self.preview_dsh),
                            ("审查新 Skill", lambda: self.open_review("Skill"))])
        headings = ttk.Frame(page)
        headings.pack(fill="x", pady=(2, 3))
        scroll_frame = ttk.Frame(page)
        scroll_frame.pack(fill="both", expand=True)
        self.matrix_canvas = tk.Canvas(scroll_frame, height=180, background="#eaf0f5", highlightthickness=0)
        scrollbar = ttk.Scrollbar(scroll_frame, command=self.matrix_canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.matrix_canvas.configure(yscrollcommand=scrollbar.set)
        self.matrix_canvas.pack(side="left", fill="both", expand=True)
        self.matrix = ttk.Frame(self.matrix_canvas)
        embedded = self.matrix_canvas.create_window((0, 0), window=self.matrix, anchor="nw")
        self.matrix_canvas.bind("<Configure>", lambda e: self.matrix_canvas.itemconfigure(embedded, width=e.width))
        self.matrix.bind("<Configure>", lambda _: self.matrix_canvas.configure(scrollregion=self.matrix_canvas.bbox("all")))
        for column, title in enumerate(("Skill", *(i.title for i in self.targets))):
            for grid in (headings, self.matrix):
                grid.columnconfigure(column, weight=2 if column == 0 else 1,
                                     minsize=210 if column == 0 else 140)
            ttk.Label(headings, text=title).grid(row=0, column=column, sticky="w", padx=7)
        ttk.Label(page, text="专有 Skill · 按实例查看").pack(anchor="w", pady=(12, 0))
        selector = ttk.Frame(page)
        selector.pack(fill="x", pady=(3, 3))
        for instance in self.targets:
            ttk.Radiobutton(selector, text=instance.title, value=instance.name, variable=self.exclusive_instance,
                            command=self.refresh_exclusive).pack(side="left", padx=(0, 12))
        self.exclusive = self.text_area(page, height=7)
        ttk.Label(page, text="启用状态来自本地文件与配置。勾选仅用于演练分发。").pack(anchor="w")

        page = self.pages["MCP"]
        ttk.Label(page, text="本机 MCP · 实例原生配置和工作台目录").pack(anchor="w")
        self.toolbar(page, [("刷新清单", self.refresh_mcp_inventory),
                            ("审查新 MCP", lambda: self.open_review("MCP")),
                            ("演练配置", self.toggle_mcp_editor)])
        columns = ("服务", *(instance.title for instance in self.targets), "接入方式")
        mcp_list = ttk.Frame(page)
        mcp_list.pack(fill="both", expand=True, pady=6)
        self.mcp_table = ttk.Treeview(mcp_list, columns=columns, show="headings", height=9)
        for column, width in zip(columns, (165, 108, 108, 124, 210)):
            self.mcp_table.heading(column, text=column)
            self.mcp_table.column(column, width=width, minwidth=82)
        scrollbar = ttk.Scrollbar(mcp_list, command=self.mcp_table.yview)
        self.mcp_table.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.mcp_table.pack(side="left", fill="both", expand=True)
        self.mcp_summary = tk.StringVar()
        ttk.Label(page, textvariable=self.mcp_summary, wraplength=840).pack(anchor="w")
        self.mcp_table.bind("<<TreeviewSelect>>", self.show_selected_mcp)
        self.mcp_editor = ttk.Frame(page)
        page = self.mcp_editor
        ttk.Label(page, text="以下设置只写入顶部所选实例的演练副本").pack(anchor="w", pady=(5, 0))
        self.mcp_name = tk.StringVar(value="codegraph")
        ttk.Entry(page, textvariable=self.mcp_name, width=34).pack(anchor="w", pady=6)
        self.mcp = self.text_area(page)
        self.toolbar(page, [("读取指定服务", self.load_mcp), ("保留服务草稿", self.remember_mcp),
                            ("预览保存", self.preview_mcp),
                            ("预览撤回", lambda: self.preview_mcp(remove=True)), ("应用预览", self.apply)])

        page = self.pages["引入审查"]
        row = ttk.Frame(page)
        row.pack(fill="x")
        ttk.Label(row, text="审查类型").pack(side="left", padx=(0, 8))
        kind = ttk.Combobox(row, textvariable=self.review_kind, values=("Skill", "MCP"), state="readonly", width=10)
        kind.pack(side="left")
        kind.bind("<<ComboboxSelected>>", lambda _: self.load_review())
        ttk.Label(page, text="本地目录、源码文件或 HTTPS URL").pack(anchor="w", pady=(8, 0))
        ttk.Entry(page, textvariable=self.source).pack(fill="x", pady=5)
        self.toolbar(page, [("选目录", self.pick_source), ("选文件", self.pick_file), ("读取", self.inspect),
                            ("复制审查任务", self.copy_task), ("导入审查结果", self.import_report)])
        self.source_view = self.text_area(page, height=8)
        ttk.Label(page, text="审查记录").pack(anchor="w")
        self.review = self.text_area(page, height=5)
        self.toolbar(page, [("保存本机记录", self.save_report)])
        self.load_review()

        page = self.pages["规则审查"]
        ttk.Label(page, text=rule_review.SCAN_SCOPE).pack(anchor="w")
        self.rule_status = tk.StringVar()
        ttk.Label(page, textvariable=self.rule_status).pack(anchor="w")
        self.toolbar(page, [("扫描现役", self.scan_rules), ("刷新待办", self.refresh_rules),
                            ("复制所选待办", self.copy_rule_task)])
        table_frame = ttk.Frame(page)
        table_frame.pack(fill="x", pady=5)
        self.rule_table = ttk.Treeview(table_frame, columns=("type", "title", "state"), show="headings", height=8)
        for column, label, width in (("type", "类型", 100), ("title", "事项", 520), ("state", "状态", 100)):
            self.rule_table.heading(column, text=label)
            self.rule_table.column(column, width=width, stretch=column == "title")
        bar = ttk.Scrollbar(table_frame, command=self.rule_table.yview)
        self.rule_table.configure(yscrollcommand=bar.set)
        bar.pack(side="right", fill="y")
        self.rule_table.pack(side="left", fill="x", expand=True)
        self.rule_table.bind("<<TreeviewSelect>>", lambda _: self.show_rule_task())
        self.rule_detail = self.text_area(page, height=8)
        self.rule_detail.configure(state="disabled")
        self.rule_items = {}
        try:
            self.refresh_rules()
        except (OSError, ValueError, KeyError) as exc:
            self.rule_status.set(f"待办清单读取失败 · {exc}")

    def refresh_rules(self):
        data = rule_review.pending(rule_review.read_queue())
        self.rule_items = {item["id"]: item for item in data["items"]}
        selection = self.rule_table.selection()
        self.rule_table.delete(*self.rule_table.get_children())
        for item in self.rule_items.values():
            self.rule_table.insert("", "end", iid=item["id"], values=(item["kind"], item["title"], item["status"]))
        if selection and selection[0] in self.rule_items:
            self.rule_table.selection_set(selection[0])
        timestamp = data["last_success"]
        detail = datetime.fromisoformat(timestamp).astimezone().strftime("%Y-%m-%d %H:%M") if timestamp else "尚未成功扫描"
        error = data["last_error"]
        failure = f" · 最近一次扫描失败（{error.get('detail', error['type'])}）" if error else ""
        coverage = data.get("coverage", {})
        count = sum(v == "scanned" for v in coverage.values())
        scope = f"{count}/{len(coverage)} 个实例" if coverage else "历史覆盖待核"
        if data.get("frozen"):
            scope += " · 冻结，按旧快照核对 " + "、".join(data["frozen"])
        self.rule_status.set(f"{len(self.rule_items)} 项待办 · {scope} · 最近成功扫描 {detail}{failure}")
        self.show_rule_task()
        return data

    def show_rule_task(self):
        selection = self.rule_table.selection()
        item = self.rule_items.get(selection[0]) if selection else None
        self.rule_detail.configure(state="normal")
        self.set_text(self.rule_detail, json.dumps(item, ensure_ascii=False, indent=2) if item else "")
        self.rule_detail.configure(state="disabled")

    def copy_rule_task(self):
        selection = self.rule_table.selection()
        if not selection:
            raise ValueError("请先选中一个待办")
        item = self.rule_items[selection[0]]
        command = rule_review.RECORD_COMMAND.format(path=REPO / "workbench/rule_review.py", **item)
        self.clipboard_clear()
        self.clipboard_append("按待办中的原文和版本只读核查。保持现役配置；MCP 配置只查工具清单或"
                              "脱敏摘要，凭据不进入审查记录。完成后用以下入口回填，结论与证据用实际内容替换。\n" +
                              command + "\n已确认结项时加 --close。\n\n" +
                              json.dumps(item, ensure_ascii=False, indent=2))
        self.rule_status.set("已复制待办")

    def scan_rules(self):
        if self.rule_scan_running:
            return
        self.rule_scan_running = True

        def worker():
            try:
                rule_review.scan()
            except (OSError, ValueError, KeyError) as exc:
                self.rule_scan_results.put(str(exc))
            else:
                self.rule_scan_results.put("")

        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self.finish_rule_scan)

    def finish_rule_scan(self):
        try:
            error = self.rule_scan_results.get_nowait()
        except Empty:
            self.after(100, self.finish_rule_scan)
            return
        self.rule_scan_running = False
        def finish():
            data = self.refresh_rules()
            if error and not data["last_error"]:
                self.rule_status.set(self.rule_status.get() + f" · {error}")
        self.attempt(finish)

    def periodic_rule_scan(self):
        try:
            last = rule_review.read_queue()["last_success"]
            if not last or datetime.now(timezone.utc) - datetime.fromisoformat(last) >= timedelta(days=1):
                self.scan_rules()
        except (OSError, ValueError, KeyError) as exc:
            self.rule_status.set(self.rule_status.get() + f" · 规则审查需要检查（{type(exc).__name__}）")
        finally:
            self.after(60 * 60 * 1000, self.periodic_rule_scan)

    def refresh_matrix(self):
        self.skill_sessions = {i.name: Rehearsal(STATE / "rehearsal", i) for i in self.targets}
        window = getattr(self, "options_window", None)
        if window and window.winfo_exists():
            window.destroy()
        self.local_skill_status = {i.name: local_skills(i) for i in self.targets}
        installed = {}
        for name, rehearsal in self.skill_sessions.items():
            rehearsal.seed()
            installed[name] = set(rehearsal.installed())
        names = sorted(set().union(*(on for on, off in self.local_skill_status.values())), key=str.casefold)
        self.common_skills = {name for name in names if sum(
            name in on for on, _ in self.local_skill_status.values()
        ) >= 2}
        for child in self.matrix.winfo_children():
            child.destroy()
        self.skill_cells.clear()
        for target in self.targets:
            for name in sorted(packages(target.name, host=target).keys() | installed[target.name]):
                self.skill_cells[target.name, name] = tk.BooleanVar(value=name in installed[target.name])
        for row, name in enumerate(name for name in names if name in self.common_skills):
            ttk.Label(self.matrix, text=name).grid(row=row, column=0, sticky="w", padx=7, pady=4)
            for col, instance in enumerate(self.targets, start=1):
                key = instance.name
                on, off = self.local_skill_status[key]
                cell = ttk.Frame(self.matrix)
                cell.grid(row=row, column=col, sticky="w", padx=7, pady=4)
                selected = self.skill_cells.get((key, name))
                if selected is not None:
                    ttk.Checkbutton(cell, variable=selected, command=self.invalidate_skill_preview).pack(side="left")
                label = "已启用" if name in on else "已停用" if name in off else "—"
                ttk.Label(cell, text=label).pack(side="left", padx=(3, 0))
        self.refresh_exclusive()

    def refresh_exclusive(self):
        on, off = self.local_skill_status[self.exclusive_instance.get()]
        rows = [f"{name}   已启用" for name in sorted(on - self.common_skills)]
        rows.extend(f"{name}   已停用" for name in sorted(off - self.common_skills))
        self.exclusive.configure(state="normal")
        self.set_text(self.exclusive, "\n".join(rows) if rows else "无专有 Skill")
        self.exclusive.configure(state="disabled")

    def preview_opencode(self):
        self.plan = None
        self.show_preview(opencode_preview(), "T3 OpenCode · 预览所选档案")

    def preview_claude(self):
        self.plan = None
        self.show_preview(claude_preview(), "T3 Claude Code · 预览所选档案")

    def preview_dsh(self):
        self.plan = None
        self.show_preview(dsh_preview(), "T3 DSH · 预览所选档案")

    def preview_production(self):
        self.plan = None
        self.show_preview(production_preview(self.session.instance), "现役计划 · 仅供核对，应用请用 CLI")

    def show_all_skill_options(self):
        window = getattr(self, "options_window", None)
        if window and window.winfo_exists():
            window.lift()
            return
        self.options_window = window = tk.Toplevel(self)
        window.title("全部演练分发项")
        window.geometry("740x520")
        notebook = ttk.Notebook(window)
        notebook.pack(fill="both", expand=True, padx=12, pady=12)
        for instance in self.targets:
            page = ttk.Frame(notebook, padding=8)
            notebook.add(page, text=instance.title)
            for row, ((key, name), selected) in enumerate(
                item for item in self.skill_cells.items() if item[0][0] == instance.name
            ):
                ttk.Checkbutton(page, text=name, variable=selected,
                                command=self.invalidate_skill_preview).grid(row=row % 15, column=row // 15, sticky="w")

    def refresh_mcp_inventory(self):
        rows, unreadable = mcp_inventory(self.targets)
        self.mcp_table.delete(*self.mcp_table.get_children())
        for row in rows:
            self.mcp_table.insert("", "end", values=row)
        detail = " · 部分实例配置不可读" if unreadable else ""
        self.mcp_summary.set(f"{len(rows)} 个服务 · 开放状态来自配置，实际调用需单独验证{detail}")

    def show_selected_mcp(self, event=None):
        selected = self.mcp_table.selection()
        if selected:
            values = self.mcp_table.item(selected[0], "values")
            self.mcp_summary.set(f"{values[0]} · {values[-1]}。开放状态来自现役配置。")

    def toggle_mcp_editor(self):
        if self.mcp_editor.winfo_manager():
            self.mcp_editor.pack_forget()
        else:
            self.mcp_editor.pack(fill="both", expand=True)

    def invalidate_skill_preview(self):
        if self.plan and self.plan[0] == "Skills":
            self.plan = None
            self.status.set("勾选已变化 · 请重新预览")

    def open_review(self, kind):
        if self.review_kind.get() != kind:
            self.review_kind.set(kind)
            self.load_review()
        self.tabs.select(self.pages["引入审查"])

    def review_path(self):
        return STATE / ("skill-review.json" if self.review_kind.get() == "Skill" else "mcp-review.json")

    def load_review(self):
        self.source.set("")
        self.inspected_source = None
        self.set_text(self.source_view, "")
        self.set_text(self.review, (read(self.review_path()) or b"").decode("utf-8"))

    def select(self, instance):
        self.target.set(instance.title)
        self.refresh()

    def refresh(self, event=None):
        def load():
            self.plan = None
            i = next(i for i in self.targets if i.title == self.target.get())
            self.session = Rehearsal(STATE / "rehearsal", i)
            self.session.seed()
            evidence = codegraph_evidence(i)
            if evidence:
                if not self.evidence_bar.winfo_manager():
                    self.evidence_bar.pack(fill="x", pady=(2, 8))
            else:
                self.evidence_bar.pack_forget()
            self.set_text(self.details, "\n".join((
                i.title, "", f"指令：{i.root / i.instruction}", f"Skills：{i.root / i.skills}",
                f"MCP：{i.root / i.mcp}", "", f"演练：{self.session.root}",
                f"演练纳管 Skills：{len(self.session.installed())}",
                "现役目录可发现的本地 Skill 文件：" + "、".join(sorted(
                    p.parent.name for p in (i.root / i.skills).glob("*/SKILL.md"))),
                "应用预览写入演练副本",
                f"CodeGraph MCP：{evidence[0]}" if evidence else "实际会话验证：本工具尚未登记",
            )))
            shared, specific = instruction_sources(i)
            self.set_text(self.shared, shared if self.shared_draft is None else self.shared_draft)
            self.set_text(self.instructions, specific)
            self.references = reference_catalog(i)
            self.refresh_reference_choices()
            if not self.skill_sessions:
                self.refresh_matrix()
                self.refresh_mcp_inventory()
            if self.mcp_draft is None:
                self.load_mcp()
            else:
                self.mcp_name.set(self.mcp_draft[0])
                self.set_text(self.mcp, self.mcp_draft[1])
            self.status.set(f"{i.title} · 应用仅写入演练副本")
        self.attempt(load)

    def refresh_reference_choices(self):
        choices = self.references[self.reference_scope.get()]
        self.reference_picker.configure(values=list(choices))
        if self.reference_choice.get() not in choices:
            self.reference_choice.set(next(iter(choices), ""))
        self.show_reference()

    def show_reference(self):
        path = self.references[self.reference_scope.get()].get(self.reference_choice.get())
        content = path.read_text(encoding="utf-8-sig") if path else "当前范围没有 Reference。"
        self.reference_path.set(str(path) if path else "")
        self.reference_view.configure(state="normal")
        self.set_text(self.reference_view, content)
        self.reference_view.configure(state="disabled")

    def show_document(self, path):
        content = (read(path) or b"").decode("utf-8-sig")
        window = tk.Toplevel(self)
        window.title(path.name)
        window.geometry("840x620")
        page = ttk.Frame(window, padding=12)
        page.pack(fill="both", expand=True)
        ttk.Label(page, text=str(path), wraplength=800).pack(anchor="w")
        box = self.text_area(page)
        self.set_text(box, content or "文件无正文。")
        box.configure(state="disabled")

    def show_live_instruction(self):
        instance = self.session.instance
        self.show_document(instance.root / instance.instruction)

    def show_codegraph_receipt(self):
        evidence = codegraph_evidence(self.session.instance)
        if evidence is None:
            return
        status, url, details = evidence
        receipt = tk.Toplevel(self)
        receipt.title("T3 Antigravity · CodeGraph 验收回执")
        receipt.geometry("760x375")
        page = ttk.Frame(receipt, padding=14)
        page.pack(fill="both", expand=True)
        box = self.text_area(page)
        self.set_text(box, "\n".join((
            status, "",
            *details, "",
            "验收基线比对仅覆盖现役 CodeGraph 配置条目。工作台未重跑工具。",
        )))
        box.configure(state="disabled")
        self.set_text(self.text_area(page, height=2), url)
        self.toolbar(page, [("在 T3 打开", lambda: self.open_receipt(url)),
                            ("复制回执链接", lambda: self.copy_receipt(url))])

    def copy_receipt(self, url):
        self.clipboard_clear()
        self.clipboard_append(url)
        self.status.set("回执链接已复制")

    def open_receipt(self, url):
        try:
            os.startfile(url)
        except OSError:
            self.copy_receipt(url)
            messagebox.showinfo("回执链接已复制", "当前 Windows 未能打开 T3 链接。可将链接粘贴到 T3。", parent=self)

    def show_preview(self, diff, title=None):
        if not diff:
            self.status.set("预览完成 · 零变更")
            return
        preview = tk.Toplevel(self)
        preview.title(title or f"发布差异 · {self.session.instance.title}")
        preview.geometry("880x570")
        box = self.text_area(preview)
        self.set_text(box, diff)
        box.configure(state="disabled")
        self.status.set("预览完成 · 检阅后在对应页应用")

    def file_plan(self, page, path, before, after, notice=""):
        self.plan = (page, path, before, after) if before != after else None
        self.show_preview(notice + "".join(difflib.unified_diff(
            before.decode().splitlines(keepends=True), after.decode().splitlines(keepends=True),
            fromfile="当前副本", tofile="计划副本",
        )))

    def preview_instructions(self):
        self.plan = None
        path = self.session.root / self.session.instance.instruction
        before = read(path) or b""
        drafts = (
            self.shared.get("1.0", "end-1c"), self.instructions.get("1.0", "end-1c"),
        )
        text, metrics = instruction_preview(self.session.instance.name, before.decode(), drafts=drafts)
        notice = f"演练入口 · {metrics['bytes']} 字节 · {metrics['characters']} 字符"
        if metrics["exceeds_observed_prefix"]:
            notice += " · 超过本端实测可见范围，不能发布"
        elif metrics["over_target"]:
            notice += " · 超过精简目标"
        self.file_plan("指令", path, before, text.encode(), notice + "\n\n")

    def remember_shared(self):
        self.shared_draft = self.shared.get("1.0", "end-1c")
        self.status.set("已保留共用草稿 · 切换实例后可预览")

    def mcp_path(self):
        return self.session.root / self.session.instance.mcp

    def load_mcp(self):
        self.mcp_draft = None
        path = self.mcp_path()
        entry = servers(read(path) or b"", path.suffix == ".toml").get(self.mcp_name.get(), {})
        self.set_text(self.mcp, json.dumps(entry, ensure_ascii=False, indent=2))

    def remember_mcp(self):
        self.mcp_draft = (self.mcp_name.get(), self.mcp.get("1.0", "end-1c"))
        self.status.set("已保留服务草稿 · 切换实例后可预览")

    def preview_mcp(self, remove=False):
        self.plan = None
        path = self.mcp_path()
        before = read(path) or b""
        entry = None if remove else json.loads(self.mcp.get("1.0", "end-1c"))
        if not remove and entry == {} and self.mcp_name.get().strip() not in servers(
            before, path.suffix == ".toml"
        ):
            self.show_preview("")
            return
        after = render_server(before, path.suffix == ".toml", self.mcp_name.get().strip(), entry)
        self.file_plan("MCP", path, before, after)

    def preview_skills(self):
        self.plan = None
        pending = []
        lines = []
        for key, rehearsal in self.skill_sessions.items():
            names = [name for (target, name), cell in self.skill_cells.items() if target == key and cell.get()]
            plan = rehearsal.skill_plan(names)
            if plan:
                pending.append((rehearsal, names, plan))
                lines.append(rehearsal.instance.title)
                for name, (before, after) in plan.items():
                    action = "撤回" if after is None else "新增" if before is None else "更新"
                    lines.append(f"  {action}  {name}")
                lines.append("")
        self.plan = ("Skills", pending) if pending else None
        self.show_preview("\n".join(lines), "演练差异 · Skills 矩阵")

    def apply_skill_matrix(self, pending):
        for rehearsal, names, plan in pending:
            selected = [name for (target, name), cell in self.skill_cells.items()
                        if target == rehearsal.instance.name and cell.get()]
            if selected != names or rehearsal.skill_plan(names) != plan:
                raise ValueError("矩阵或副本已变化，请重新预览")
        completed = []
        try:
            for rehearsal, names, plan in pending:
                rehearsal.apply_skills(names, plan)
                completed.append(rehearsal.instance.title)
        except (OSError, ValueError, RuntimeError) as exc:
            if completed:
                self.plan = None
                self.refresh_matrix()
                raise RuntimeError(f"已应用：{'、'.join(completed)}。后续实例失败：{exc}") from exc
            raise
        self.refresh_matrix()
        return "、".join(completed)

    def apply(self):
        if not self.plan:
            raise ValueError("请先生成有变更的预览")
        if self.tabs.tab(self.tabs.select(), "text") != self.plan[0]:
            raise ValueError("请在生成预览的页面应用")
        is_matrix = self.plan[0] == "Skills"
        destination = "选定实例的演练副本" if is_matrix else f"{self.session.instance.title} 的演练副本"
        if not messagebox.askokcancel("应用预览", f"应用最近一次预览到{destination}？", parent=self):
            return
        if is_matrix:
            result = self.apply_skill_matrix(self.plan[1])
        else:
            _, path, before, after = self.plan
            if read(path) != before:
                raise ValueError("副本发生变动，请重新预览")
            import tempfile
            backup = Path(tempfile.mkdtemp(prefix="config-", dir=self.session.root))
            atomic_write(backup / path.name, before)
            atomic_write(path, after)
            if read(path) != after:
                raise RuntimeError("应用后的内容校验失败")
            result = f"备份：{backup}"
        self.refresh()
        self.status.set(f"已应用到演练副本 · {result}")

    def pick_source(self):
        folder = filedialog.askdirectory(parent=self)
        if folder:
            self.source.set(folder)

    def pick_file(self):
        path = filedialog.askopenfilename(parent=self)
        if path:
            self.source.set(path)

    def inspect(self):
        value = self.source.get().strip()
        if not value:
            raise ValueError("请填写来源")
        kind = self.review_kind.get()
        self.status.set("正在读取源码入口")
        def worker():
            try:
                self.source_results.put((kind, value, read_source(value, kind), None))
            except (OSError, ValueError, KeyError) as exc:
                self.source_results.put((kind, value, None, str(exc)))
        threading.Thread(target=worker, daemon=True).start()
        self.after(100, self.receive_source)

    def receive_source(self):
        try:
            kind, value, result, error = self.source_results.get_nowait()
        except Empty:
            self.after(100, self.receive_source)
            return
        if kind != self.review_kind.get() or value != self.source.get().strip():
            return
        if error:
            self.status.set(error)
            return
        body, self.source_files = result
        self.inspected_source = value
        listing = "\n".join(self.source_files)
        self.set_text(self.source_view, body + ("\n\n文件清单\n" + listing if listing else ""))
        self.status.set("源码已读取 · 等待在 Harness 中审查")

    def copy_task(self):
        source = self.source.get().strip()
        if not source:
            raise ValueError("请填写来源")
        targets = "、".join(i.title for i in self.targets)
        files = "\n".join(self.source_files[:50]) if source == self.inspected_source else ""
        kind = self.review_kind.get()
        checks = ("核对版本、SKILL.md、实际引用、脚本与插件依赖。"
                  if kind == "Skill" else "核对实现、启动入口、传输、客户端配置、认证及工具权限。")
        request = (f"请只读审查 {kind} 来源：{source}\n目标：{targets}。\n"
                   + checks + "逐目标给出可直接用、需适配、宿主专用或证据不足。"
                   "区分源码判断和运行验证。需要改造时先拟候选与最小验例。未经授权请勿安装、执行第三方脚本或部署。"
                   "\n可返回 JSON 对象 source、revision、targets、candidate、evidence，便于工作台导入。")
        if files:
            request += "\n已发现的文件或引用：\n" + files
        self.clipboard_clear()
        self.clipboard_append(request)
        self.status.set("审查任务已复制")

    def import_report(self):
        path = filedialog.askopenfilename(parent=self, filetypes=[("JSON", "*.json")])
        if not path:
            return
        data = json.loads(Path(path).read_bytes())
        if not isinstance(data, dict):
            raise ValueError("审查结果须为 JSON 对象")
        self.set_text(self.review, json.dumps(data, ensure_ascii=False, indent=2))

    def save_report(self):
        record_file = self.review_path()
        clean_path(record_file)
        data = self.review.get("1.0", "end-1c").strip()
        atomic_write(record_file, data.encode())
        self.status.set("已保存本机审查记录")


if __name__ == "__main__":
    try:
        app = Workbench()
        app.mainloop()
    except Exception as exc:
        window = tk.Tk()
        window.withdraw()
        messagebox.showerror("工作台无法启动", str(exc), parent=window)
        window.destroy()
