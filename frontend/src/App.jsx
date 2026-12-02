
import { useRef, useState } from "react";
import "./App.css";
// This is the main App component for the frontend of the Enterprise AI platform.
const API = "http://127.0.0.1:8000";
// change this to your backend URL if differentcanges
export default function App() {
  const fileInput = useRef(null);

  const [documents, setDocuments] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: "Hello! Upload a document and ask me anything about its contents.",
    },
  ]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [zoom, setZoom] = useState(100);
  const [sidebarOpen, setSidebarOpen] = useState(true);

  async function uploadDocument(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    const formData = new FormData();
    formData.append("file", file);

    setUploading(true);

    try {
      const response = await fetch(`${API}/upload`, {
        method: "POST",
        body: formData,
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Upload failed");
      }

      const document = {
        id: data.document_id || crypto.randomUUID(),
        name: file.name,
        chunks: data.total_chunks || 0,
        previewUrl: URL.createObjectURL(file),
        type: file.type,
      };

      setDocuments((previous) => [document, ...previous]);
      setSelectedDoc(document);
      setMessages([
        {
          role: "assistant",
          content: `Your document "${file.name}" has been uploaded successfully. You can now ask questions about it.`,
        },
      ]);
    } catch (error) {
      alert(error.message || "Could not connect to the backend.");
    } finally {
      setUploading(false);
      event.target.value = "";
    }
  }

  async function sendMessage(event) {
    event.preventDefault();

    const text = question.trim();
    if (!text || loading) return;

    setMessages((previous) => [
      ...previous,
      { role: "user", content: text },
    ]);

    setQuestion("");
    setLoading(true);

    try {
      // This assumes your backend has POST /ask with {"question": "..."}.
      const response = await fetch(`${API}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: text,
          document_id: selectedDoc?.id || null,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Could not get an answer");
      }

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: data.answer || data.response || "No answer was returned.",
        },
      ]);
    } catch (error) {
      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: `I couldn't get an answer: ${error.message}. Please check your backend chat endpoint.`,
        },
      ]);
    } finally {
      setLoading(false);
    }
  }

  function startNewChat() {
    setMessages([
      {
        role: "assistant",
        content: "Hello! What would you like to know about your documents?",
      },
    ]);
  }

  return (
    <div className="app-shell">
      {/* SIDEBAR */}
      <aside className={`sidebar ${sidebarOpen ? "" : "sidebar-hidden"}`}>
        <div className="brand">
          <div className="brand-logo">✦</div>
          <span>Enterprise AI</span>
          <button
            className="collapse-btn"
            onClick={() => setSidebarOpen(false)}
            title="Collapse sidebar"
          >
            «
          </button>
        </div>

        <button
          className="new-document-btn"
          onClick={() => fileInput.current?.click()}
        >
          <span>＋</span> New Document
        </button>

        <input
          ref={fileInput}
          type="file"
          accept=".pdf,.txt"
          hidden
          onChange={uploadDocument}
        />

        <div className="sidebar-search">
          <span>⌕</span>
          <input placeholder="Search documents" />
        </div>

        <div className="sidebar-section">
          <p className="section-title">YOUR DOCUMENTS</p>

          {documents.length === 0 ? (
            <p className="empty-sidebar">No documents uploaded yet.</p>
          ) : (
            documents.map((doc) => (
              <button
                className={`document-item ${
                  selectedDoc?.id === doc.id ? "active" : ""
                }`}
                key={doc.id}
                onClick={() => setSelectedDoc(doc)}
              >
                <span className="document-icon">▤</span>
                <span className="document-name">{doc.name}</span>
              </button>
            ))
          )}
        </div>

        <div className="sidebar-section history-section">
          <p className="section-title">CHAT HISTORY</p>
          <button className="history-item" onClick={startNewChat}>
            ◉ New conversation
          </button>
          <button className="history-item" onClick={startNewChat}>
            ◉ Ask about documents
          </button>
        </div>

        <div className="sidebar-bottom">
          <div className="profile-avatar">AI</div>
          <div>
            <strong>Enterprise User</strong>
            <small>Local AI Workspace</small>
          </div>
          <span className="online-dot" />
        </div>
      </aside>

      {/* MAIN WORKSPACE */}
      <main className="workspace">
        <header className="topbar">
          <div className="topbar-left">
            {!sidebarOpen && (
              <button
                className="icon-button"
                onClick={() => setSidebarOpen(true)}
              >
                ☰
              </button>
            )}
            <div>
              <h3>
                {selectedDoc ? selectedDoc.name : "Enterprise AI Workspace"}
              </h3>
              <p>Document Intelligence Platform</p>
            </div>
          </div>

          <div className="topbar-right">
            <span className="status-label">
              <span className="online-dot" /> System Online
            </span>
            <button className="icon-button" onClick={startNewChat}>
              ＋
            </button>
          </div>
        </header>

        <div className="panels">
          {/* PDF VIEWER */}
          <section className="document-panel">
            <div className="panel-heading">
              <div>
                <span className="panel-heading-icon">▤</span>
                <strong>Document Viewer</strong>
              </div>
              <span className="file-type">
                {selectedDoc ? selectedDoc.name.split(".").pop()?.toUpperCase() : "PDF / TXT"}
              </span>
            </div>

            <div className="document-content">
              {selectedDoc?.type === "application/pdf" ? (
                <iframe
                  title="PDF document viewer"
                  src={`${selectedDoc.previewUrl}#toolbar=0`}
                  className="pdf-frame"
                  style={{ transform: `scale(${zoom / 100})`, transformOrigin: "top center" }}
                />
              ) : selectedDoc ? (
                <div className="document-placeholder">
                  <div className="large-file-icon">▤</div>
                  <h3>{selectedDoc.name}</h3>
                  <p>This text document has been uploaded and indexed.</p>
                  <p>{selectedDoc.chunks} chunks stored in the knowledge base.</p>
                </div>
              ) : (
                <div className="document-placeholder">
                  <div className="large-file-icon">▤</div>
                  <h3>Your documents appear here</h3>
                  <p>Upload a PDF or TXT file to start exploring.</p>
                  <button
                    className="outline-button"
                    onClick={() => fileInput.current?.click()}
                  >
                    ＋ Upload document
                  </button>
                </div>
              )}
            </div>

            <div className="viewer-toolbar">
              <button
                onClick={() => setZoom((value) => Math.max(50, value - 10))}
              >
                −
              </button>
              <span>{zoom}%</span>
              <button
                onClick={() => setZoom((value) => Math.min(150, value + 10))}
              >
                +
              </button>
              <span className="toolbar-divider" />
              <span className="page-indicator">Document preview</span>
            </div>
          </section>

          {/* AI CHAT */}
          <section className="chat-panel">
            <div className="chat-heading">
              <div className="assistant-icon">✦</div>
              <div>
                <strong>AI Knowledge Assistant</strong>
                <small>Ask questions about your documents</small>
              </div>
              <span className="chat-online">Online</span>
            </div>

            <div className="messages-area">
              {messages.map((message, index) => (
                <div
                  className={`message-row ${message.role}`}
                  key={index}
                >
                  {message.role === "assistant" && (
                    <div className="message-avatar">✦</div>
                  )}
                  <div className="message-content">
                    <div className="message-bubble">
                      {message.content}
                    </div>
                    <small>
                      {message.role === "user" ? "You" : "Enterprise AI"}
                    </small>
                  </div>
                  {message.role === "user" && (
                    <div className="user-avatar">U</div>
                  )}
                </div>
              ))}

              {loading && (
                <div className="typing-indicator">
                  <span />
                  <span />
                  <span />
                  AI is thinking...
                </div>
              )}
            </div>

            <div className="chat-footer">
              {!selectedDoc && (
                <p className="chat-hint">
                  Upload a document to ask questions about its contents.
                </p>
              )}

              <form className="chat-input-box" onSubmit={sendMessage}>
                <textarea
                  placeholder="Ask anything about your document..."
                  value={question}
                  onChange={(event) => setQuestion(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === "Enter" && !event.shiftKey) {
                      event.preventDefault();
                      event.currentTarget.form.requestSubmit();
                    }
                  }}
                  rows={1}
                />
                <button
                  type="submit"
                  className="send-button"
                  disabled={loading || !question.trim()}
                >
                  ➤
                </button>
              </form>

            </div>
          </section>
        </div>
      </main>
    </div>
  );
}
