import * as vscode from 'vscode';

export function activate(context: vscode.ExtensionContext) {
  const provider = new ChatViewProvider();
  context.subscriptions.push(
    vscode.window.registerWebviewViewProvider('codegraph-ai.chatView', provider),
    vscode.commands.registerCommand('codegraph-ai.openChat', async () => {
      await vscode.commands.executeCommand('workbench.view.extension.codegraph-ai');
    })
  );
}

class ChatViewProvider implements vscode.WebviewViewProvider {
  resolveWebviewView(view: vscode.WebviewView): void {
    view.webview.options = { enableScripts: true };
    view.webview.html = this.getHtml();

    view.webview.onDidReceiveMessage(async (message) => {
      if (message.type !== 'send' || typeof message.text !== 'string') return;
      try {
        const config = vscode.workspace.getConfiguration('codegraph-ai');
        const backendUrl = config.get<string>('backendUrl', 'http://127.0.0.1:8000');
        const workspace = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath ?? null;

        const response = await fetch(`${backendUrl}/chat`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            message: message.text,
            workspace,
            active_file: vscode.window.activeTextEditor?.document.uri.fsPath ?? null
          })
        });
        if (!response.ok) throw new Error(`Backend returned ${response.status}`);
        const data = await response.json() as { reply: string };
        view.webview.postMessage({ type: 'reply', text: data.reply });
      } catch (error) {
        const detail = error instanceof Error ? error.message : String(error);
        view.webview.postMessage({ type: 'reply', text: `Could not reach CodeGraph AI backend: ${detail}` });
      }
    });
  }

  private getHtml(): string {
    return /* html */ `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<style>
body { font-family: var(--vscode-font-family); color: var(--vscode-foreground); padding: 12px; }
#messages { display:flex; flex-direction:column; gap:10px; margin-bottom:12px; }
.message { white-space:pre-wrap; overflow-wrap:anywhere; padding:9px; border-radius:6px; background:var(--vscode-textBlockQuote-background); }
textarea { box-sizing:border-box; width:100%; min-height:90px; resize:vertical; color:var(--vscode-input-foreground); background:var(--vscode-input-background); border:1px solid var(--vscode-input-border); padding:8px; }
button { margin-top:8px; padding:7px 12px; color:var(--vscode-button-foreground); background:var(--vscode-button-background); border:0; cursor:pointer; }
button:hover { background:var(--vscode-button-hoverBackground); }
.small { opacity:.7; font-size:11px; margin-bottom:10px; }
</style>
</head>
<body>
  <div class="small">Repository-aware engineering assistant · Read-only preview</div>
  <div id="messages"><div class="message">Hi! Ask me to explain this repository, find a symbol, or investigate a bug.</div></div>
  <textarea id="prompt" placeholder="Ask CodeGraph AI..."></textarea>
  <button id="send">Send</button>
<script>
const vscode = acquireVsCodeApi();
const messages = document.getElementById('messages');
const prompt = document.getElementById('prompt');
function addMessage(text) {
  const el = document.createElement('div');
  el.className = 'message';
  el.textContent = text;
  messages.appendChild(el);
}
document.getElementById('send').addEventListener('click', () => {
  const text = prompt.value.trim();
  if (!text) return;
  addMessage('You: ' + text);
  vscode.postMessage({ type: 'send', text });
  prompt.value = '';
});
window.addEventListener('message', event => {
  if (event.data.type === 'reply') addMessage('CodeGraph AI: ' + event.data.text);
});
prompt.addEventListener('keydown', event => {
  if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) document.getElementById('send').click();
});
</script>
</body>
</html>`;
  }
}

export function deactivate() {}
