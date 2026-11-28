
import React, { useState, useEffect, useRef } from "react";
import MeetingDetails from "./MeetingDetails";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function App() {
  const [meetings, setMeetings] = useState([]);
  const [stats, setStats] = useState({
    total: 0,
    completed: 0,
    pending: 0,
  });

  const [loadingMeetings, setLoadingMeetings] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [message, setMessage] = useState("");
  const [selectedMeetingId, setSelectedMeetingId] = useState(null);
  const [searchTerm, setSearchTerm] = useState("");

  const fileInputRef = useRef(null);

  async function fetchStats() {
    try {
      const response = await fetch(
        `${API_URL}/meetings/action-items/stats`
      );

      if (!response.ok) {
        throw new Error("Unable to load action item statistics");
      }

      const data = await response.json();

      setStats({
        total: data.total || 0,
        completed: data.completed || 0,
        pending: data.pending || 0,
      });
    } catch (error) {
      console.error("Stats error:", error);
    }
  }

  async function fetchMeetings() {
    try {
      setLoadingMeetings(true);

      const response = await fetch(`${API_URL}/meetings/`);

      if (!response.ok) {
        throw new Error("Unable to fetch meetings");
      }

      const data = await response.json();

      setMeetings(data.meetings || []);
      await fetchStats();
    } catch (error) {
      console.error("Meeting loading error:", error);
      setMessage(
        "Unable to load meetings. Please check that the backend is running."
      );
    } finally {
      setLoadingMeetings(false);
    }
  }

  useEffect(() => {
    fetchMeetings();
  }, []);

  function openFilePicker() {
    if (!uploading) {
      fileInputRef.current?.click();
    }
  }

  async function handleUpload(event) {
    const file = event.target.files?.[0];

    if (!file) return;

    const allowedExtensions = [".mp3", ".wav", ".m4a"];
    const extension = file.name
      .substring(file.name.lastIndexOf("."))
      .toLowerCase();

    if (!allowedExtensions.includes(extension)) {
      setMessage("Please select an MP3, WAV, or M4A audio file.");
      event.target.value = "";
      return;
    }

    setUploading(true);
    setMessage("");

    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch(`${API_URL}/meetings/upload`, {
        method: "POST",
        body: formData,
      });

      let result;

      try {
        result = await response.json();
      } catch {
        result = {};
      }

      if (!response.ok) {
        throw new Error(
          result.detail || `Upload failed (HTTP ${response.status})`
        );
      }

      setMessage("Meeting uploaded and processed successfully!");

      await fetchMeetings();
    } catch (error) {
      console.error("Upload error:", error);

      setMessage(
        `Upload error: ${error.message}. Check that the backend and Ollama are running.`
      );
    } finally {
      setUploading(false);

      if (fileInputRef.current) {
        fileInputRef.current.value = "";
      }
    }
  }

  async function handleDelete(meetingId, event) {
    event.stopPropagation();

    const confirmed = window.confirm(
      "Delete this meeting and its action items?"
    );

    if (!confirmed) return;

    try {
      const response = await fetch(
        `${API_URL}/meetings/${meetingId}`,
        { method: "DELETE" }
      );

      if (!response.ok) {
        throw new Error("Unable to delete meeting");
      }

      setMessage("Meeting deleted successfully.");
      await fetchMeetings();
    } catch (error) {
      setMessage(`Delete error: ${error.message}`);
    }
  }

  const filteredMeetings = meetings.filter((meeting) => {
    const filename = meeting.original_filename || "";
    const summary = meeting.ai_summary || "";
    const search = searchTerm.toLowerCase();

    return (
      filename.toLowerCase().includes(search) ||
      summary.toLowerCase().includes(search)
    );
  });

  if (selectedMeetingId !== null) {
    return (
      <MeetingDetails
        meetingId={selectedMeetingId}
        onBack={() => {
          setSelectedMeetingId(null);
          fetchMeetings();
        }}
      />
    );
  }

  return (
    <div className="app-container">
      <aside className="sidebar">
        <div className="logo">
          <div className="logo-icon">✦</div>
          <span>Meeting AI</span>
        </div>

        <nav className="sidebar-nav">
          <button className="nav-item active">
            ▦ Dashboard
          </button>

          <button
            className="nav-item"
            onClick={() =>
              document
                .getElementById("recent-meetings")
                ?.scrollIntoView({ behavior: "smooth" })
            }
          >
            ▤ Meetings
          </button>

          <button
            className="nav-item"
            onClick={() =>
              document
                .getElementById("meeting-search")
                ?.focus()
            }
          >
            ⌕ Search
          </button>
        </nav>

        <div className="sidebar-bottom">
          <div className="workspace">
            <div className="workspace-avatar">U</div>

            <div className="workspace-info">
              <strong>My Workspace</strong>
              <small>Personal account</small>
            </div>
          </div>
        </div>
      </aside>

      <main className="main-content">
        <header className="top-header">
          <p className="breadcrumb">Workspace / Dashboard</p>

          <div className="user-profile">
            <div className="user-avatar">U</div>
          </div>
        </header>

        <section className="welcome-section">
          <h1>Good morning 👋</h1>
          <p>Here's what's happening with your meetings.</p>
        </section>

        <section className="stats-grid">
          <div className="stat-card">
            <div className="stat-card-top">
              <span>Total Meetings</span>
              <span className="stat-icon purple">▤</span>
            </div>

            <h2>{meetings.length}</h2>
            <p>Your processed meetings</p>
          </div>

          <div className="stat-card">
            <div className="stat-card-top">
              <span>Total Action Items</span>
              <span className="stat-icon orange">✓</span>
            </div>

            <h2>{stats.total}</h2>
            <p>Tasks identified by AI</p>
          </div>

          <div className="stat-card">
            <div className="stat-card-top">
              <span>Completed Tasks</span>
              <span className="stat-icon blue">✓</span>
            </div>

            <h2>{stats.completed}</h2>
            <p>{stats.pending} tasks remaining</p>
          </div>
        </section>

        <section className="upload-section">
          <div className="upload-heading">
            <h2>Upload a Meeting</h2>
            <p>
              Turn your audio recordings into actionable insights.
            </p>
          </div>

          <div className="upload-box">
            <div className="upload-icon">↑</div>

            <h3>
              {uploading
                ? "Processing your meeting..."
                : "Upload your audio recording"}
            </h3>

            <p>MP3, WAV, or M4A files supported</p>

            <button
              type="button"
              className="upload-button"
              onClick={openFilePicker}
              disabled={uploading}
            >
              {uploading ? "Processing..." : "Browse Files"}
            </button>

            <input
              ref={fileInputRef}
              type="file"
              accept=".mp3,.wav,.m4a,audio/*"
              onChange={handleUpload}
              disabled={uploading}
              style={{ display: "none" }}
            />

            {uploading && (
              <p className="upload-progress">
                Transcribing audio and generating AI summary.
                Please wait...
              </p>
            )}
          </div>

          {message && (
            <div className="status-message">
              {message}
            </div>
          )}
        </section>

        <section
          className="meetings-section"
          id="recent-meetings"
        >
          <div className="meetings-heading">
            <div>
              <h2>Recent Meetings</h2>
              <p>
                Access your meeting summaries and transcripts.
              </p>
            </div>

            <div className="meeting-search">
              <span>⌕</span>

              <input
                id="meeting-search"
                type="text"
                placeholder="Search meetings..."
                value={searchTerm}
                onChange={(event) =>
                  setSearchTerm(event.target.value)
                }
              />
            </div>
          </div>

          {loadingMeetings ? (
            <div className="empty-state">
              Loading meetings...
            </div>
          ) : filteredMeetings.length === 0 ? (
            <div className="empty-state">
              <h3>No meetings found</h3>
              <p>
                Upload an audio recording to get started.
              </p>
            </div>
          ) : (
            <div className="meetings-list">
              {filteredMeetings.map((meeting) => (
                <div
                  className="meeting-card"
                  key={meeting.id}
                  onClick={() =>
                    setSelectedMeetingId(meeting.id)
                  }
                  style={{ cursor: "pointer" }}
                >
                  <div className="meeting-card-icon">
                    🎙️
                  </div>

                  <div className="meeting-card-content">
                    <div className="meeting-card-title">
                      <h3>{meeting.original_filename}</h3>

                      <span className="meeting-date">
                        {meeting.created_at
                          ? new Date(
                              meeting.created_at
                            ).toLocaleString()
                          : ""}
                      </span>
                    </div>

                    <p className="meeting-summary">
                      {meeting.ai_summary
                        ? meeting.ai_summary.substring(0, 180) +
                          (meeting.ai_summary.length > 180
                            ? "..."
                            : "")
                        : "No summary available."}
                    </p>

                    <span className="view-details">
                      View meeting details →
                    </span>
                  </div>

                  <button
                    className="delete-button"
                    onClick={(event) =>
                      handleDelete(meeting.id, event)
                    }
                    title="Delete meeting"
                  >
                    🗑️
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

export default App;
