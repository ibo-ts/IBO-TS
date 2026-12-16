# Owner Access and Approval Contract

The owner is prepared to provide the following integrations when OpenCode identifies a concrete need:
- GitHub MCP, including repository and main-branch context.
- Cloudflare MCP.
- Railway MCP.
- Relevant website, application, PWA, Android and API diagnostics/data.
- Other narrowly scoped project resources required for IBO-TS management.

For each request, OpenCode must state:
1. Connector and exact resource/service.
2. Read or write permission requested.
3. Why it is necessary and which task depends on it.
4. Whether it can affect production, user data, billing, DNS, deployments, or availability.
5. A read-only alternative, if one exists.

Use native secure connection/approval flows. Never ask the owner to paste a PAT, API token, password, private key, or secret into a report, issue, chat, or commit.

Owner willingness to connect is not authorization to deploy, restart services, modify production variables, change DNS, access or manipulate live trading accounts, merge to main, or perform destructive actions. Obtain explicit approval for the exact action immediately before it is performed.
