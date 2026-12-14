'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { DatabaseSync } = require('node:sqlite');

const install = process.argv[2];
if (!install || !path.isAbsolute(install)) {
  throw new Error('Expected an absolute CodeGraph installation path');
}

process.env.CODEGRAPH_MCP_TOOLS = 'status,search,explore';
process.env.DO_NOT_TRACK = '1';

const dist = path.join(install, 'lib', 'dist');
const directory = require(path.join(dist, 'directory.js'));
const dbIndex = require(path.join(dist, 'db', 'index.js'));
const sqliteAdapter = require(path.join(dist, 'db', 'sqlite-adapter.js'));
const migrations = require(path.join(dist, 'db', 'migrations.js'));
const CodeGraph = require(path.join(dist, 'index.js')).default;
const { MCPEngine } = require(path.join(dist, 'mcp', 'engine.js'));
const { MCPSession } = require(path.join(dist, 'mcp', 'session.js'));
const { StdioTransport } = require(path.join(dist, 'mcp', 'transport.js'));

const GITIGNORE_MARKER = '# CodeGraph data files';

function norm(p) {
  const resolved = path.resolve(p);
  return process.platform === 'win32' ? resolved.toLowerCase() : resolved;
}

function isSameOrInside(candidate, ancestor) {
  const rel = path.relative(norm(ancestor), norm(candidate));
  return rel === '' || (!rel.startsWith('..') && !path.isAbsolute(rel));
}

function findNearestGitRoot(startPath) {
  let current = path.resolve(startPath);
  try {
    if (fs.existsSync(current) && !fs.statSync(current).isDirectory()) {
      current = path.dirname(current);
    }
  } catch {
    return null;
  }
  while (true) {
    if (fs.existsSync(path.join(current, '.git'))) {
      return current;
    }
    const parent = path.dirname(current);
    if (parent === current) return null;
    current = parent;
  }
}

function findIndexWithinCheckout(startPath) {
  let current = path.resolve(startPath);
  if (!fs.existsSync(current)) return { root: null, gitRoot: null };
  if (!fs.statSync(current).isDirectory()) current = path.dirname(current);
  const gitRoot = findNearestGitRoot(current);
  while (true) {
    const cgDir = directory.getCodeGraphDir(current);
    if (fs.existsSync(cgDir)) {
      return { root: current, gitRoot };
    }
    if (gitRoot && norm(current) === norm(gitRoot)) {
      return { root: null, gitRoot };
    }
    const parent = path.dirname(current);
    if (parent === current) return { root: null, gitRoot };
    current = parent;
  }
}

function isStaleDefaultGitignore(content) {
  if (!content.trimStart().startsWith(GITIGNORE_MARKER)) return false;
  return !content.split('\n').some((line) => line.trim() === '*');
}

function resolveZeroWriteOpenTarget(dbPath) {
  const resolved = path.resolve(dbPath);
  const hasWal = fs.existsSync(resolved + '-wal');
  const hasShm = fs.existsSync(resolved + '-shm');
  if (hasWal && !hasShm) {
    throw new Error(
      `CodeGraph WAL sidecar state is incomplete (-wal exists without -shm; read-only mode refuses opening to avoid creating -shm): ${resolved}`
    );
  }
  if (!hasWal) {
    return { target: `${pathToFileURL(resolved).href}?immutable=1`, immutable: true };
  }
  return { target: resolved, immutable: false };
}

function assertReadOnlySafe(projectRoot) {
  const resolvedRoot = path.resolve(projectRoot);
  const cgDir = path.resolve(directory.getCodeGraphDir(resolvedRoot));
  let dirStat;
  try {
    dirStat = fs.lstatSync(cgDir);
  } catch {
    throw new Error(`CodeGraph index unavailable (missing .codegraph): ${resolvedRoot}`);
  }
  if (!dirStat.isDirectory() || dirStat.isSymbolicLink()) {
    throw new Error(`CodeGraph directory must be a physical directory: ${cgDir}`);
  }

  const dbPath = path.resolve(dbIndex.getDatabasePath(resolvedRoot));
  if (!isSameOrInside(dbPath, cgDir)) {
    throw new Error(`CodeGraph database path is outside ${cgDir}`);
  }
  let dbStat;
  try {
    dbStat = fs.lstatSync(dbPath);
  } catch {
    throw new Error(`CodeGraph database missing: ${dbPath}`);
  }
  if (!dbStat.isFile() || dbStat.isSymbolicLink()) {
    throw new Error(`CodeGraph database must be a regular file: ${dbPath}`);
  }

  const gitignorePath = path.join(cgDir, '.gitignore');
  let giStat;
  try {
    giStat = fs.lstatSync(gitignorePath);
  } catch {
    throw new Error(`CodeGraph .gitignore missing (read-only mode refuses auto-repair): ${gitignorePath}`);
  }
  if (!giStat.isFile() || giStat.isSymbolicLink()) {
    throw new Error(`CodeGraph .gitignore must be a regular file: ${gitignorePath}`);
  }
  let giContent;
  try {
    giContent = fs.readFileSync(gitignorePath, 'utf-8');
  } catch {
    throw new Error(`CodeGraph .gitignore unreadable (read-only mode refuses auto-repair): ${gitignorePath}`);
  }
  if (isStaleDefaultGitignore(giContent)) {
    throw new Error(`CodeGraph .gitignore is stale (read-only mode refuses auto-upgrade): ${gitignorePath}`);
  }

  const { target } = resolveZeroWriteOpenTarget(dbPath);
  let db;
  try {
    db = new DatabaseSync(target, { readOnly: true });
    const row = db.prepare('SELECT max(version) AS v FROM schema_versions').get();
    const version = row && typeof row.v === 'number' ? row.v : Number(row && row.v);
    if (version !== migrations.CURRENT_SCHEMA_VERSION) {
      throw new Error(
        `CodeGraph schema version ${version} != ${migrations.CURRENT_SCHEMA_VERSION} (read-only mode refuses migration)`
      );
    }
  } finally {
    if (db) {
      try { db.close(); } catch { /* ignore */ }
    }
  }
}

// Guard SQLite opens: refuse incomplete WAL (-wal without -shm), use ?immutable=1 when no WAL exists.
const origCreateDatabase = sqliteAdapter.createDatabase;
sqliteAdapter.createDatabase = (dbPath, options = {}) => {
  const roOpts = { ...options, readOnly: true };
  if (typeof dbPath === 'string' && !dbPath.startsWith('file:')) {
    const { target } = resolveZeroWriteOpenTarget(dbPath);
    return origCreateDatabase(target, roOpts);
  }
  return origCreateDatabase(dbPath, roOpts);
};

// Guard directory.isInitialized so it never opens SQLite without our zero-write preflight.
directory.isInitialized = (projectRoot) => {
  try {
    assertReadOnlySafe(projectRoot);
    return true;
  } catch {
    return false;
  }
};

// Guard all upstream CodeGraph open paths so no read-only call can ever write .gitignore or migrate DB.
const origOpen = CodeGraph.open.bind(CodeGraph);
const origOpenSync = CodeGraph.openSync.bind(CodeGraph);
CodeGraph.open = async (projectRoot, options = {}) => {
  assertReadOnlySafe(projectRoot);
  return origOpen(projectRoot, { ...options, readOnly: true, sync: false });
};
CodeGraph.openSync = (projectRoot, options = {}) => {
  assertReadOnlySafe(projectRoot);
  return origOpenSync(projectRoot, { ...options, readOnly: true, sync: false });
};

// Resolve default & explicit project roots strictly within the target Git checkout without unsafe SQLite probes.
directory.findNearestCodeGraphRoot = (startPath) => {
  const { root } = findIndexWithinCheckout(startPath);
  if (!root) return null;
  try {
    assertReadOnlySafe(root);
    return root;
  } catch {
    return null;
  }
};
directory.findIndexedSubprojectRoots = () => [];
directory.resolveServerRoot = (searchFrom) => {
  const root = directory.findNearestCodeGraphRoot(searchFrom);
  return { root, candidates: [], viaSubScan: false };
};

const engine = new MCPEngine({ readOnly: true, watch: false, queryPool: false });
const handler = engine.getToolHandler();
const execute = handler.execute.bind(handler);
const queries = new Set(['codegraph_status', 'codegraph_search', 'codegraph_explore']);

let defaultSearchRoot = null;
let opChain = Promise.resolve();

function withReadOnlyLock(fn) {
  // Serialize init / tools/list / tools/call so no open connection can outlive an operation;
  // StdioTransport resolves client responses (e.g. roots/list) outside these handlers, so no deadlock.
  const run = opChain.then(fn, fn);
  opChain = run.then(() => {}, () => {});
  return run;
}

function rememberDefaultRoot(searchFrom) {
  if (typeof searchFrom === 'string' && searchFrom.trim()) {
    defaultSearchRoot = searchFrom;
    engine.setProjectPathHint(searchFrom);
  }
}

function releaseReadOnlyConnections() {
  for (const [, cg] of handler.projectCache) {
    try { cg.close(); } catch { /* ignore */ }
  }
  handler.projectCache.clear();
  handler.projectUsedAt.clear();
  if (engine.cg) {
    try { engine.cg.close(); } catch { /* ignore */ }
    engine.cg = null;
    handler.setDefaultCodeGraph(null);
  }
  if (defaultSearchRoot) {
    engine.setProjectPathHint(defaultSearchRoot);
  }
}

// Preserve client-specified workspace root (rootUri / workspaceFolders / roots/list) and release handles after init.
let insideLock = false;
const origEnsureInitialized = engine.ensureInitialized.bind(engine);
engine.ensureInitialized = async (searchFrom) => {
  const work = async () => {
    rememberDefaultRoot(searchFrom);
    try {
      await origEnsureInitialized(searchFrom);
    } finally {
      releaseReadOnlyConnections();
    }
  };
  return insideLock ? work() : withReadOnlyLock(async () => {
    insideLock = true;
    try { return await work(); } finally { insideLock = false; }
  });
};

const origRetryInitializeSync = engine.retryInitializeSync.bind(engine);
engine.retryInitializeSync = (searchFrom) => {
  const target = defaultSearchRoot || searchFrom;
  if (!defaultSearchRoot && typeof target === 'string' && target.trim()) {
    rememberDefaultRoot(target);
  }
  return origRetryInitializeSync(target);
};

handler.execute = async (name, args, state) => {
  if (!queries.has(name)) {
    throw new Error('CodeGraph tool is outside the read-only query set');
  }
  // Always start from a clean handle state so every call observes current WAL/SHM state on disk.
  releaseReadOnlyConnections();
  if (args && typeof args.projectPath === 'string' && args.projectPath.trim()) {
    const { root, gitRoot } = findIndexWithinCheckout(args.projectPath);
    if (!root) {
      const scope = gitRoot ? ` within Git checkout ${gitRoot}` : '';
      throw new Error(`CodeGraph index unavailable${scope} for ${args.projectPath}; read source instead`);
    }
    assertReadOnlySafe(root);
  } else {
    const defaultHint = defaultSearchRoot || engine.getProjectPath() || process.cwd();
    const { root, gitRoot } = findIndexWithinCheckout(defaultHint);
    if (!root) {
      const scope = gitRoot ? ` within Git checkout ${gitRoot}` : '';
      throw new Error(`CodeGraph index unavailable${scope} for ${defaultHint}; read source instead`);
    }
    assertReadOnlySafe(root);
    if (!engine.hasDefaultCodeGraph()) {
      origRetryInitializeSync(defaultHint);
    }
  }
  try {
    return await execute(name, args, state);
  } finally {
    releaseReadOnlyConnections();
  }
};

let session;
const transport = new StdioTransport({
  exitOnClose: false,
  onClose: () => {
    session.stop();
    void engine.stop().catch(() => { process.exitCode = 1; });
  },
});
session = new MCPSession(transport, engine);
const origHandleToolsList = session.handleToolsList.bind(session);
session.handleToolsList = (request) => withReadOnlyLock(async () => {
  insideLock = true;
  try {
    return await origHandleToolsList(request);
  } finally {
    releaseReadOnlyConnections();
    insideLock = false;
  }
});
const origHandleToolsCall = session.handleToolsCall.bind(session);
session.handleToolsCall = (request) => withReadOnlyLock(async () => {
  insideLock = true;
  try {
    return await origHandleToolsCall(request);
  } finally {
    releaseReadOnlyConnections();
    insideLock = false;
  }
});
session.start();
