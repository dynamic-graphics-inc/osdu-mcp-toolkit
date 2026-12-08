# Azure Authentication

The server supports one authentication method: the OAuth authorization code grant. You sign in as yourself in the browser, and no token ever goes into configuration.

## Setup

- **App registration**: On the OSDU app registration (or a client registration authorized for it):
  - Under **Authentication**, add the **Mobile and desktop applications** platform with the redirect URI `http://localhost`. Entra ignores the port when matching localhost redirects, so an existing `http://localhost:8080` entry works too. The server listens on a free port it picks for each sign-in.
  - Set **Allow public client flows** to **Yes**
- **Environment Variables**:
  - `OSDU_GRANT_TYPE`: `authorization_code`
  - `OSDU_BASE_URL`: Base URL of the OSDU platform
  - `OSDU_PARTITION_ID`: Data partition ID
  - `OSDU_AUTH_CLIENT_ID`: The app registration's client ID
  - `OSDU_AUTH_DISCOVERY_URL`: Your tenant's authority URL, `https://login.microsoftonline.com/<tenant-id>`. For a sovereign cloud, use that cloud's host, e.g. `https://login.microsoftonline.us/<tenant-id>`.
  - `OSDU_AUTH_SCOPE`: The OSDU resource scope, e.g. `<osdu-app-id>/.default`. Required, because the signing-in client (for example the Azure CLI, `04b07795-8ddb-461a-bbee-02f9e1bf7b46`) is often not the OSDU app. If it isn't, that client must be authorized on the OSDU app; see [Authorization Setup](#authorization-setup).

**Example:**
```bash
claude mcp add osdu-mcp-toolkit uvx --from /path/to/osdu_mcp_toolkit.whl osdu-mcp-toolkit \
  -e "OSDU_GRANT_TYPE=authorization_code" \
  -e "OSDU_BASE_URL=https://your-osdu.com" \
  -e "OSDU_PARTITION_ID=your-partition" \
  -e "OSDU_AUTH_CLIENT_ID=your-osdu-app-id" \
  -e "OSDU_AUTH_DISCOVERY_URL=https://login.microsoftonline.com/your-tenant-id" \
  -e "OSDU_AUTH_SCOPE=your-osdu-app-id/.default"
```

**How it works:**
- The first time a tool needs a token, the server opens your default browser to sign in. Finish within 5 minutes. If your MCP client times out that first call while you sign in, retry it.
- MSAL saves the tokens to `~/.osdu-mcp-toolkit/msal_token_cache.bin`, encrypted by the OS: DPAPI on Windows, Keychain on macOS, libsecret on Linux. Every server instance shares this cache, and MSAL refreshes tokens silently, so later calls and restarts need no browser.
- The browser opens again only when your Entra session ends, for example after a password reset, a revoked session, or a Conditional Access policy asking you to sign in again.
- To switch users, delete the cache file. The next tool call opens the browser.

**Requirements:** The machine running the MCP client needs a browser and an OS keyring. If no encrypted storage is available (for example, Linux without libsecret), the server refuses rather than writing tokens unencrypted.

## Client Secret (Confidential Client)

Use this when the app registration can't be a public client, for example when its redirect URI is on the **Web** platform, or when you can't turn on **Allow public client flows**. Entra then refuses a public sign-in with `AADSTS7000218` ("client_assertion or client_secret required"). The sign-in is the same browser flow with the same encrypted cache. The difference is that the server sends a client secret to Entra when it redeems the authorization code and when it refreshes tokens.

- **App registration**:
  - Under **Certificates & secrets**, choose **New client secret**, then copy its **Value**. Entra shows it only once. The **Secret ID** is not the secret.
  - Under **Authentication**, add the **Web** platform with a loopback redirect URI, e.g. `http://localhost:8400`. It must be `http://localhost` or `http://127.0.0.1`, because the server receives the sign-in on this machine.
- **Environment Variables**, in addition to those above:
  - `OSDU_AUTH_CLIENT_SECRET`: The secret's Value. Setting it is what switches the server to a confidential client.
  - `OSDU_AUTH_REDIRECT_URL`: The redirect URI you registered, e.g. `http://localhost:8400`. The server listens on its port during sign-in. If you leave it out, the server picks a free port and uses `http://localhost:<port>`.

**Example:**
```bash
claude mcp add osdu-mcp-toolkit uvx --from /path/to/osdu_mcp_toolkit.whl osdu-mcp-toolkit \
  -e "OSDU_GRANT_TYPE=authorization_code" \
  -e "OSDU_BASE_URL=https://your-osdu.com" \
  -e "OSDU_PARTITION_ID=your-partition" \
  -e "OSDU_AUTH_CLIENT_ID=your-osdu-app-id" \
  -e "OSDU_AUTH_DISCOVERY_URL=https://login.microsoftonline.com/your-tenant-id" \
  -e "OSDU_AUTH_SCOPE=your-osdu-app-id/.default" \
  -e "OSDU_AUTH_CLIENT_SECRET=your-client-secret-value" \
  -e "OSDU_AUTH_REDIRECT_URL=http://localhost:8400"
```

**Keep the secret safe:** your MCP client stores it in plain text in its configuration file (for Claude Code, `~/.claude.json`, or `.mcp.json` for project scope). Don't commit that file, and replace the secret before it expires.

**Common Issues:**
- **"This app registration requires a client secret"** (`AADSTS7000218`): set `OSDU_AUTH_CLIENT_SECRET`, or enable **Allow public client flows** and use the public-client setup above.
- **"Azure rejected the client secret"** (`AADSTS7000215`, `AADSTS7000222`): the value is wrong or expired. Use the secret's Value, not its ID, or create a new secret.
- **"The redirect URI does not match"** (`AADSTS50011`): set `OSDU_AUTH_REDIRECT_URL` to exactly a redirect URI registered on the app's Web platform.
- **"Could not listen on port"**: another process holds the port. Free it, or register and configure a different one.

## Authorization Setup

If `OSDU_AUTH_CLIENT_ID` is the OSDU app itself, no additional setup is needed. If it is another client (for example the Azure CLI), authorize that client on the OSDU app:

1. **Navigate to your OSDU application** in **App registrations**
2. **Go to Expose an API** → **Authorized client applications**
3. **Click Add a client application**
4. **Enter the client ID** of the signing-in client (Azure CLI: `04b07795-8ddb-461a-bbee-02f9e1bf7b46`)
5. **Select the `user_impersonation` scope**
6. **Click Add**

**Common Issues:**
- **"Invalid resource"** or a consent error: the client hasn't been authorized. Follow the setup above, and check `OSDU_AUTH_SCOPE`.
- **"Azure did not recognize the authority"**: check `OSDU_AUTH_DISCOVERY_URL`.

## Domain Configuration

OSDU deployments use different data domain formats for Access Control Lists (ACL). See [Domain Configuration](./domain.md) to determine your data domain and avoid ACL format errors.

---

Configure your MCP client: [Claude Code](../mcp-usage/claude_code.md) · [Claude Desktop](../mcp-usage/claude_desktop.md) · [VS Code](../mcp-usage/vs_code.md)
