
import React, { useEffect, useState } from "react";
import "./App.css";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

function MeetingDetails({ meetingId, onBack }) {
  const [meeting, setMeeting] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [filter, setFilter] = useState("all");
  const [updatingTask, setUpdatingTask] = useState(null);
  const [updateError, setUpdateError] = useState("");

  useEffect(() => {
    async function fetchMeetingDetails() {
      try {
        setLoading(true);
        setError("");

        const response = await fetch(
          `${API_URL}/meetings/${meetingId}`
        );

        if (!response.ok) {
          throw new Error("Could not load meeting details.");
        }

        const data = await response.json();
        setMeeting(data);
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    }

    fetchMeetingDetails();
  }, [meetingId]);

  async function toggleTask(item) {
    const newStatus =
      item.status === "completed" ? "pending" : "completed";

    setUpdatingTask(item.id);
    setUpdateError("");

    try {
      const response = await fetch(
        `${API_URL}/meetings/action-items/${item.id}`,
        {
          method: "PATCH",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ status: newStatus }),
        }
      );

      if (!response.ok) {
        const result = await response.json().catch(() => ({}));
        throw new Error(
          result.detail || "Could not update task."
        );
      }

      const updatedItem = await response.json();

      setMeeting((previous) => ({
        ...previous,
        action_items: (previous.action_items || []).map((task) =>
          task.id === updatedItem.id ? updatedItem : task
        ),
      }));
    } catch (err) {
      setUpdateError(err.message);
    } finally {
      setUpdatingTask(null);
    }
  }

  if (loading) {
    return (
      <div className="meeting-details-page">
        <button className="back-button" onClick={onBack}>
          ← Back to Dashboard
        </button>
        <div className="details-loading">
          Loading meeting details...
        </div>
      </div>
    );
  }

  if (error || !meeting) {
    return (
      <div className="meeting-details-page">
        <button className="back-button" onClick={onBack}>
          ← Back to Dashboard
        </button>
        <div className="details-error">
          {error || "Meeting not found."}
        </div>
      </div>
    );
  }

  const summary = meeting.ai_summary || "";
  const transcript =
    meeting.transcription || "No transcript available.";
  const actionItems = meeting.action_items || [];

  function cleanMarkdown(text) {
    return (text || "")
      .replace(/\*\*/g, "")
      .replace(/\*/g, "")
      .replace(/^#+\s*/gm, "")
      .trim();
  }

  function extractSection(text, sectionName) {
    const lines = text.split("\n");
    const headings = [
      "Meeting Summary",
      "Key Points",
      "Decisions Made",
      "Decisions",
      "Action Items",
      "Note",
    ];

    let collecting = false;
    const result = [];

    for (const line of lines) {
      const cleanLine = line
        .replace(/\*\*/g, "")
        .replace(/^#+\s*/, "")
        .replace(/:$/, "")
        .trim();

      const matchedHeading = headings.find(
        (heading) =>
          cleanLine.toLowerCase() === heading.toLowerCase()
      );

      if (matchedHeading) {
        if (
          matchedHeading.toLowerCase() ===
          sectionName.toLowerCase()
        ) {
          collecting = true;
          continue;
        } else if (collecting) {
          break;
        }
      }

      if (collecting) result.push(line);
    }

    return result.join("\n").trim();
  }

  function parseList(text) {
    if (!text) return [];

    return text
      .split("\n")
      .map((line) =>
        line
          .replace(/^\s*[-*•]\s*/, "")
          .replace(/^\s*\d+\.\s*/, "")
          .trim()
      )
      .filter((line) => {
        if (!line) return false;

        const lower = line.toLowerCase();

        return ![
          "none mentioned",
          "none identified",
          "no decisions",
          "no action items",
        ].some((phrase) => lower.startsWith(phrase));
      });
  }

  const meetingSummary =
    extractSection(summary, "Meeting Summary") || summary;

  const keyPoints = parseList(
    extractSection(summary, "Key Points")
  );

  const decisions = parseList(
    extractSection(summary, "Decisions Made") ||
    extractSection(summary, "Decisions")
  );

  const note = extractSection(summary, "Note");

  const completedCount = actionItems.filter(
    (item) => item.status === "completed"
  ).length;

  const pendingCount = actionItems.length - completedCount;

  const visibleItems = actionItems.filter((item) => {
    if (filter === "completed") {
      return item.status === "completed";
    }

    if (filter === "pending") {
      return item.status !== "completed";
    }

    return true;
  });

  const progress = actionItems.length
    ? Math.round(
        (completedCount / actionItems.length) * 100
      )
    : 0;

  return (
    <div className="meeting-details-page">
      <div className="details-header">
        <button className="back-button" onClick={onBack}>
          ← Back to Dashboard
        </button>

        <div className="meeting-title-section">
          <h1>{meeting.original_filename}</h1>
          <p className="meeting-subtitle">
            AI-generated meeting intelligence
          </p>
        </div>
      </div>

      <section className="details-card summary-card">
        <div className="section-heading">
          <span className="section-icon">✨</span>
          <h2>AI Summary</h2>
        </div>

        <div className="summary-text">
          {cleanMarkdown(meetingSummary)}
        </div>
      </section>

      <section className="details-card">
        <div className="section-heading">
          <span className="section-icon">💡</span>
          <h2>Key Points</h2>
        </div>

        {keyPoints.length > 0 ? (
          <ul className="details-list">
            {keyPoints.map((point, index) => (
              <li key={index}>{cleanMarkdown(point)}</li>
            ))}
          </ul>
        ) : (
          <p className="empty-section">
            No key points available.
          </p>
        )}
      </section>

      <section className="details-card">
        <div className="section-heading">
          <span className="section-icon">🎯</span>
          <h2>Decisions</h2>
        </div>

        {decisions.length > 0 ? (
          <ul className="details-list">
            {decisions.map((decision, index) => (
              <li key={index}>
                {cleanMarkdown(decision)}
              </li>
            ))}
          </ul>
        ) : (
          <p className="empty-section">
            No decisions were mentioned in this meeting.
          </p>
        )}
      </section>

      {note && (
        <section className="details-card">
          <div className="section-heading">
            <span className="section-icon">📝</span>
            <h2>Note</h2>
          </div>

          <p className="summary-text">
            {cleanMarkdown(note)}
          </p>
        </section>
      )}

      <section className="details-card action-management-card">
        <div className="section-heading">
          <span className="section-icon">✅</span>
          <h2>Action Item Management</h2>
        </div>

        <div className="task-stat-grid">
          <div className="task-stat">
            <span>Total</span>
            <strong>{actionItems.length}</strong>
          </div>

          <div className="task-stat">
            <span>Pending</span>
            <strong>{pendingCount}</strong>
          </div>

          <div className="task-stat">
            <span>Completed</span>
            <strong>{completedCount}</strong>
          </div>
        </div>

        <div className="progress-heading">
          <span>Completion progress</span>
          <strong>{progress}%</strong>
        </div>

        <div className="progress-track">
          <div
            className="progress-fill"
            style={{ width: `${progress}%` }}
          />
        </div>

        <div className="task-filters">
          {["all", "pending", "completed"].map((option) => (
            <button
              key={option}
              className={`task-filter ${
                filter === option ? "active" : ""
              }`}
              onClick={() => setFilter(option)}
            >
              {option.charAt(0).toUpperCase() +
                option.slice(1)}
            </button>
          ))}
        </div>

        {updateError && (
          <p className="details-error">{updateError}</p>
        )}

        {visibleItems.length > 0 ? (
          <div className="action-items-list">
            {visibleItems.map((item) => (
              <div
                className={`action-item ${
                  item.status === "completed"
                    ? "completed"
                    : ""
                }`}
                key={item.id}
              >
                <input
                  type="checkbox"
                  checked={item.status === "completed"}
                  disabled={updatingTask === item.id}
                  onChange={() => toggleTask(item)}
                />

                <div className="action-item-content">
                  <span className="action-item-text">
                    {item.task}
                  </span>

                  <div className="action-item-meta">
                    <span>
                      Owner: {item.owner || "Not specified"}
                    </span>

                    <span>
                      Deadline: {item.deadline || "Not specified"}
                    </span>
                  </div>
                </div>

                <span
                  className={`task-status ${
                    item.status === "completed"
                      ? "status-completed"
                      : "status-pending"
                  }`}
                >
                  {item.status || "pending"}
                </span>
              </div>
            ))}
          </div>
        ) : (
          <p className="empty-section">
            {actionItems.length === 0
              ? "No actionable tasks were identified in this meeting."
              : "No tasks match this filter."}
          </p>
        )}
      </section>

      <section className="details-card transcript-card">
        <div className="section-heading">
          <span className="section-icon">📄</span>
          <h2>Full Transcript</h2>
        </div>

        <div className="transcript-text">
          {transcript}
        </div>
      </section>
    </div>
  );
}

export default MeetingDetails;
