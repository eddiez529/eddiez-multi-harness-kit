# Windows Automation Boundaries

Use only the section that applies to the PowerShell operation. Test a
diagnostic hypothesis on an authorized, isolated example before relying
on it with a specific application or provider.

- [COM, Office And Shortcuts](#com-office-and-shortcuts)
- [Windows Scheduled Tasks](#windows-scheduled-tasks)
- [Cloud Files And Reparse Points](#cloud-files-and-reparse-points)
- [Launching Across PowerShell Editions](#launching-across-powershell-editions)

## COM, Office And Shortcuts

**When** an Office call fails to bind optional arguments or a saved
`.lnk` differs from its original, check the actual automation interface.

**Possible misreading.** `0x80070057` alone cannot tell you whether the
call reached COM. A shortcut's `Save()` can rewrite bytes even when its
logical properties are unchanged.

**Check.** Verify the method signature and argument order. In 5.1, cast
each value to the required type instead of converting every value to a
string. If the interface supports named arguments, try the eight-parameter
`Type.InvokeMember` overload with matching values and parameter names in
place of positional `[Type]::Missing` placeholders. A managed method test
checks the binder only. Verify the actual Office interface separately.

For shortcuts, inspect only relevant, authorized copies. After an authorized
save, reopen the file with a fresh COM object and compare the target,
arguments, working directory and other required properties. Check original
bytes separately wherever byte preservation is required.

**Stop** if ownership or the permitted changes are unclear. Close only
objects under exclusive control. Shared callers can use the same runtime
callable wrapper. Avoid unconditional `FinalReleaseComObject` or forced
`GC.Collect()` during cleanup.

## Windows Scheduled Tasks

**When** registering a task or diagnosing an unexpected run, identify it by
its task folder and name.

**Possible misreading.** Registration can succeed even if verification
fails. A date in or before 1900 has no universal meaning across providers
and fields.

**Check.** Read back the definition and runtime information separately.
Match the principal type (user or group), expected SID and logon type.
Compare the triggers, time basis and actions, including the executable,
arguments and working directory. Interpret a missing or unusual timestamp
against the field's documented contract. Check the expected result for
any claimed run.

**Stop** before retrying if the registration may have taken effect.
Preserve the error, reconcile the live definition and any run effects,
and resolve identity or permission mismatches before further changes.

## Cloud Files And Reparse Points

**When** a path under OneDrive or another sync provider affects traversal,
copying or deletion, check the path components as well as the final item.

**Possible misreading.** Even a hydrated file can have `ReparsePoint` set
and an empty `LinkType`. A lexical path prefix cannot establish where an
operation will land.

**Check.** Use authorized metadata queries to identify the exact reparse
tag, attributes and provider state. Match the platform's documented tag
and flags. A `0x9000xxxx` prefix alone cannot classify the item. Verify
the resolved target stays inside the approved root before following it.

**Stop** the dependent operation for unknown tags, uncertain containment
or unapproved hydration or synchronization effects.

## Launching Across PowerShell Editions

**When** Windows PowerShell 5.1 and PowerShell 7 run different stages,
check the child in the environment that will actually launch it.

**Possible misreading.** The parent's module or API may be unavailable in
the child. For example, the static `[IO.File]::GetAccessControl` method
on .NET Framework is absent on the .NET runtime used by PowerShell 7.
Captured 5.1 output can include serialized records marked `#< CLIXML`.

**Check.** Verify the executable, edition, bitness, module source and
required API in the child. Use `-STA` only for components that require it.
For scripts shared by both hosts, 7-bit ASCII with LF is a conservative
text subset. For non-ASCII 5.1 scripts, explicit UTF-8 with a BOM can
avoid legacy decoding. Prefer a script file over rebuilding code with
`ScriptBlock::Create`. Capture stdout, stderr and exit status separately.
Identify serialized streams before parsing the intended payload.

**Stop** if the child cannot load the intended module or the payload
cannot be separated reliably. Avoid blanket `PSModulePath` resets, forced
imports and stripping unexpected output to make parsing succeed.
