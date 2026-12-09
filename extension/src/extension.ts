
import * as vscode from 'vscode';
import { existsSync } from 'node:fs';
import { join } from 'node:path';

export function activate(context: vscode.ExtensionContext) {
  const provider = new ChatViewProvider();

  context.subscriptions.push(
    vscode.window.registerWebviewViewProvider(
      'codegraph-ai.chatView',
      provider
    ),
    vscode.commands.registerCommand('codegraph-ai.openChat', async () => {
      await vscode.commands.executeCommand(
        'workbench.view.extension.codegraph-ai'
      );
    })
  );
}

class ChatViewProvider implements vscode.WebviewViewProvider {
  resolveWebviewView(view: vscode.WebviewView): void {
    view.webview.options = {
      enableScripts: true
    };

    view.webview.html = this.getHtml();

    view.webview.onDidReceiveMessage(async (message) => {
      const config = vscode.workspace.getConfiguration('codegraph-ai');

      const backendUrl = config.get<string>(
        'backendUrl',
        'http://127.0.0.1:8000'
      );

      // Detect the complete CodeGraph AI repository root.
      const workspaceFolders = vscode.workspace.workspaceFolders ?? [];

      const repositoryFolder = workspaceFolders.find((folder) => {
        const root = folder.uri.fsPath;

        return (
          existsSync(join(root, '.git')) &&
          existsSync(join(root, 'backend')) &&
          existsSync(join(root, 'extension'))
        );
      });

      const workspace = repositoryFolder?.uri.fsPath ?? null;

      console.log(
        'Workspace folders:',
        workspaceFolders.map((folder) => folder.uri.fsPath)
      );

      console.log('Detected repository:', workspace);

      // Handle repository indexing.
      if (message.type === 'index') {
        if (!workspace) {
          view.webview.postMessage({
            type: 'reply',
            text:
              'Could not detect the repository root. ' +
              'Please add the complete CodeGraph AI repository to the workspace.'
          });
          return;
        }

        try {
          view.webview.postMessage({
            type: 'reply',
            text: 'Indexing repository...'
          });

          const response = await fetch(
            `${backendUrl}/workspace/index`,
            {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json'
              },
              body: JSON.stringify({
                workspace_path: workspace
              })
            }
          );

          if (!response.ok) {
            const errorData = await response.json().catch(() => ({})) as {
              detail?: string;
            };

            throw new Error(
              errorData.detail ?? `Backend returned ${response.status}`
            );
          }

          const data = await response.json() as {
            summary: {
              files_indexed: number;
              symbols_found: number;
              imports_found: number;
              total_size_bytes: number;
              skipped_files: number;
            };
          };

          const stats = data.summary;

          view.webview.postMessage({
            type: 'reply',
            text:
              'Repository indexing completed successfully!\n\n' +
              `Files indexed: ${stats.files_indexed}\n` +
              `Symbols found: ${stats.symbols_found}\n` +
              `Imports found: ${stats.imports_found}\n` +
              `Total size: ${(stats.total_size_bytes / 1024 / 1024).toFixed(2)} MB\n` +
              `Skipped files: ${stats.skipped_files}`
          });
        } catch (error) {
          const detail =
            error instanceof Error ? error.message : String(error);

          view.webview.postMessage({
            type: 'reply',
            text: `Repository indexing failed: ${detail}`
          });
        }

        return;
      }

      // Ignore unsupported messages.
      if (message.type !== 'send' || typeof message.text !== 'string') {
        return;
      }

      // Handle normal chat messages.
      try {
        const response = await fetch(`${backendUrl}/chat`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json'
          },
          body: JSON.stringify({
            message: message.text,
            workspace,
            active_file:
              vscode.window.activeTextEditor?.document.uri.fsPath ?? null
          })
        });

        if (!response.ok) {
          throw new Error(`Backend returned ${response.status}`);
        }

        const data = await response.json() as {
          reply: string;
        };

        view.webview.postMessage({
          type: 'reply',
          text: data.reply
        });
      } catch (error) {
        const detail =
          error instanceof Error ? error.message : String(error);

        view.webview.postMessage({
          type: 'reply',
          text: `Could not reach CodeGraph AI backend: ${detail}`
        });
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
body {
  font-family: var(--vscode-font-family);
  color: var(--vscode-foreground);
  padding: 12px;
}

#messages {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin-bottom: 12px;
}

.message {
  white-space: pre-wrap;
  overflow-wrap: anywhere;
  padding: 9px;
  border-radius: 6px;
  background: var(--vscode-textBlockQuote-background);
}

textarea {
  box-sizing: border-box;
  width: 100%;
  min-height: 90px;
  resize: vertical;
  color: var(--vscode-input-foreground);
  background: var(--vscode-input-background);
  border: 1px solid var(--vscode-input-border);
  padding: 8px;
}

button {
  margin-top: 8px;
  margin-right: 5px;
  padding: 7px 12px;
  color: var(--vscode-button-foreground);
  background: var(--vscode-button-background);
  border: 0;
  cursor: pointer;
}

button:hover {
  background: var(--vscode-button-hoverBackground);
}

button:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.small {
  opacity: 0.7;
  font-size: 11px;
  margin-bottom: 10px;
}
</style>
</head>

<body>
  <div class="small">
    Repository-aware engineering assistant · Read-only preview
  </div>

  <div id="messages">
    <div class="message">
      Hi! Ask me to explain this repository, find a symbol, or investigate a bug.
    </div>
  </div>

  <textarea id="prompt" placeholder="Ask CodeGraph AI..."></textarea>

  <div>
    <button id="send">Send</button>
    <button id="index">Index Repository</button>
  </div>

<script>
const vscode = acquireVsCodeApi();

const messages = document.getElementById('messages');
const prompt = document.getElementById('prompt');
const indexButton = document.getElementById('index');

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

  vscode.postMessage({
    type: 'send',
    text
  });

  prompt.value = '';
});

indexButton.addEventListener('click', () => {
  indexButton.disabled = true;

  addMessage('You: Index Repository');

  vscode.postMessage({
    type: 'index'
  });
});

window.addEventListener('message', event => {
  if (event.data.type === 'reply') {
    addMessage('CodeGraph AI: ' + event.data.text);

    if (
      event.data.text.includes('indexing completed successfully') ||
      event.data.text.includes('Repository indexing failed') ||
      event.data.text.includes('Could not detect the repository root')
    ) {
      indexButton.disabled = false;
    }
  }
});

prompt.addEventListener('keydown', event => {
  if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
    document.getElementById('send').click();
  }
});
</script>
</body>
</html>`;
  }
}

export function deactivate() {}
