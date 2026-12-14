'use strict';

const path = require('node:path');

const install = process.argv[2];
if (!install || !path.isAbsolute(install)) {
  throw new Error('Expected an absolute CodeGraph installation path');
}

process.env.CODEGRAPH_MCP_TOOLS = 'status,search,explore';
process.env.DO_NOT_TRACK = '1';
const modules = path.join(install, 'lib', 'dist', 'mcp');
const { MCPEngine } = require(path.join(modules, 'engine.js'));
const { MCPSession } = require(path.join(modules, 'session.js'));
const { StdioTransport } = require(path.join(modules, 'transport.js'));

const engine = new MCPEngine({ readOnly: true, watch: false, queryPool: false });
const handler = engine.getToolHandler();
const execute = handler.execute.bind(handler);
const queries = new Set(['codegraph_status', 'codegraph_search', 'codegraph_explore']);
handler.execute = (name, args, state) => {
  if (!queries.has(name)) throw new Error('CodeGraph tool is outside the read-only query set');
  return execute(name, args, state);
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
session.start();
