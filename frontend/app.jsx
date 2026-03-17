const { useEffect, useRef, useState } = React;

const API_URL = "/api/simulation";
const MAX_RANGE = 50000;
const MAX_HISTORY = 20;

function formatConfidence(value) {
    return `${Math.round((value || 0) * 100)}%`;
}

function formatTime(isoString) {
    if (!isoString) return "--";
    const date = new Date(isoString);
    if (Number.isNaN(date.getTime())) return "--";
    return date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

function getTargetCoordinates(target, radius, centerX, centerY) {
    const distanceRatio = Math.min(target.object.distance / MAX_RANGE, 1);
    const r = distanceRatio * radius;
    const theta = (target.object.heading - 90) * (Math.PI / 180);

    return {
        x: centerX + r * Math.cos(theta),
        y: centerY + r * Math.sin(theta),
    };
}

const StatusStrip = ({ targets, selectedTarget, actions }) => {
    const criticalCount = targets.filter(
        target => target.analysis.priority_category === "Critical"
    ).length;
    const anomalyCount = targets.filter(target => target.analysis.is_anomaly).length;
    const highPriorityCount = targets.filter(target =>
        ["Critical", "High"].includes(target.analysis.priority_category)
    ).length;
    const lastAction = actions[0];

    return (
        <section className="status-strip">
            <div className="status-card">
                <span className="status-label">Tracks</span>
                <strong>{targets.length}</strong>
            </div>
            <div className="status-card">
                <span className="status-label">High Threats</span>
                <strong>{highPriorityCount}</strong>
            </div>
            <div className="status-card danger">
                <span className="status-label">Critical</span>
                <strong>{criticalCount}</strong>
            </div>
            <div className="status-card warning">
                <span className="status-label">Anomalies</span>
                <strong>{anomalyCount}</strong>
            </div>
            <div className="status-card wide">
                <span className="status-label">Selection</span>
                <strong>
                    {selectedTarget
                        ? `${selectedTarget.classification.predicted_class} / ID ${selectedTarget.object.id}`
                        : "Awaiting target"}
                </strong>
            </div>
            <div className="status-card wide">
                <span className="status-label">Last Action</span>
                <strong>
                    {lastAction
                        ? `${lastAction.action} / ID ${lastAction.targetId}`
                        : "No operator actions yet"}
                </strong>
            </div>
        </section>
    );
};

const RadarScope = ({ targets, selectedId, onSelect }) => {
    const canvasRef = useRef(null);
    const angleRef = useRef(0);
    const targetsRef = useRef(targets);
    const selectedRef = useRef(selectedId);

    useEffect(() => {
        targetsRef.current = targets;
        selectedRef.current = selectedId;
    }, [targets, selectedId]);

    useEffect(() => {
        let animationFrameId;
        const canvas = canvasRef.current;
        if (!canvas) return undefined;

        const ctx = canvas.getContext("2d");

        const resizeCanvas = () => {
            const size = Math.min(canvas.parentElement.clientWidth - 32, 720);
            canvas.width = size;
            canvas.height = size;
        };

        const render = () => {
            angleRef.current = (angleRef.current + 1.5) % 360;
            const angle = angleRef.current;

            const displayWidth = canvas.width;
            const displayHeight = canvas.height;
            const radius = displayWidth / 2;
            const centerX = radius;
            const centerY = radius;

            ctx.fillStyle = "rgba(2, 8, 18, 0.22)";
            ctx.fillRect(0, 0, displayWidth, displayHeight);

            ctx.strokeStyle = "rgba(94, 193, 255, 0.15)";
            ctx.lineWidth = 1;
            for (let r = 60; r < radius; r += 60) {
                ctx.beginPath();
                ctx.arc(centerX, centerY, r, 0, 2 * Math.PI);
                ctx.stroke();
            }

            ctx.beginPath();
            ctx.moveTo(centerX, 0);
            ctx.lineTo(centerX, displayHeight);
            ctx.moveTo(0, centerY);
            ctx.lineTo(displayWidth, centerY);
            ctx.stroke();

            ctx.save();
            ctx.translate(centerX, centerY);
            ctx.rotate((angle * Math.PI) / 180);

            ctx.beginPath();
            ctx.moveTo(0, 0);
            ctx.lineTo(0, -radius);
            const gradient = ctx.createLinearGradient(0, 0, 0, -radius);
            gradient.addColorStop(0, "rgba(109, 211, 255, 0)");
            gradient.addColorStop(1, "rgba(109, 211, 255, 0.95)");
            ctx.strokeStyle = gradient;
            ctx.lineWidth = 2;
            ctx.stroke();

            ctx.beginPath();
            ctx.moveTo(0, 0);
            ctx.arc(0, 0, radius, -Math.PI / 2, -Math.PI / 2 + 0.16);
            ctx.fillStyle = "rgba(109, 211, 255, 0.08)";
            ctx.fill();
            ctx.restore();

            const currentTargets = Array.isArray(targetsRef.current) ? targetsRef.current : [];
            const currentSelected = selectedRef.current;

            currentTargets.forEach(target => {
                if (!target?.object) return;

                const { x, y } = getTargetCoordinates(target, radius, centerX, centerY);
                const isSelected = target.object.id === currentSelected;
                const isCritical = target.analysis.priority_category === "Critical";
                const isAnomaly = target.analysis.is_anomaly;

                ctx.beginPath();
                ctx.arc(x, y, isSelected ? 7 : 4.5, 0, 2 * Math.PI);

                if (isCritical) {
                    ctx.fillStyle = Math.floor(Date.now() / 220) % 2 === 0 ? "#ff5c5c" : "#9f1c1c";
                } else if (isAnomaly) {
                    ctx.fillStyle = "#ffd166";
                } else if (target.classification.predicted_class === "Unknown") {
                    ctx.fillStyle = "#b8f2e6";
                } else {
                    ctx.fillStyle = "#6dd3ff";
                }
                ctx.fill();

                ctx.fillStyle = "#dff7ff";
                ctx.font = '11px "Share Tech Mono", monospace';
                ctx.fillText(String(target.object.id), x + 10, y + 4);

                if (isSelected) {
                    ctx.beginPath();
                    ctx.arc(x, y, 14, 0, 2 * Math.PI);
                    ctx.strokeStyle = "rgba(255,255,255,0.85)";
                    ctx.lineWidth = 1.2;
                    ctx.stroke();

                    const vLen = (target.object.velocity / 1000) * 28;
                    const theta = (target.object.heading - 90) * (Math.PI / 180);
                    ctx.beginPath();
                    ctx.moveTo(x, y);
                    ctx.lineTo(x + vLen * Math.cos(theta), y + vLen * Math.sin(theta));
                    ctx.strokeStyle = "rgba(255,255,255,0.45)";
                    ctx.stroke();
                }
            });

            animationFrameId = requestAnimationFrame(render);
        };

        resizeCanvas();
        render();
        window.addEventListener("resize", resizeCanvas);

        return () => {
            window.removeEventListener("resize", resizeCanvas);
            cancelAnimationFrame(animationFrameId);
        };
    }, []);

    const handleCanvasClick = event => {
        const canvas = canvasRef.current;
        if (!canvas || targets.length === 0) return;

        const rect = canvas.getBoundingClientRect();
        const clickX = ((event.clientX - rect.left) / rect.width) * canvas.width;
        const clickY = ((event.clientY - rect.top) / rect.height) * canvas.height;
        const radius = canvas.width / 2;
        const centerX = radius;
        const centerY = radius;

        let nearest = null;
        let nearestDistance = Number.POSITIVE_INFINITY;

        targets.forEach(target => {
            const { x, y } = getTargetCoordinates(target, radius, centerX, centerY);
            const distance = Math.hypot(clickX - x, clickY - y);
            if (distance < nearestDistance) {
                nearest = target;
                nearestDistance = distance;
            }
        });

        if (nearest && nearestDistance < 24) {
            onSelect(nearest.object.id);
        }
    };

    return (
        <section className="radar-card">
            <div className="radar-card-header">
                <div>
                    <p className="eyebrow">Tracking Grid</p>
                    <h2>Radar Scope</h2>
                </div>
                <p className="card-meta">Tap blips or select a target from the list.</p>
            </div>
            <div className="radar-section">
                <canvas ref={canvasRef} onClick={handleCanvasClick} />
            </div>
        </section>
    );
};

const ThreatList = ({ targets, selectedId, onSelect }) => {
    return (
        <section className="panel threat-panel">
            <div className="panel-header">
                <div>
                    <p className="eyebrow">Threat Queue</p>
                    <h2>Detected Objects</h2>
                </div>
                <span className="badge">{targets.length} active</span>
            </div>
            <div className="list-content">
                {targets.length === 0 ? (
                    <div className="empty-state">Waiting for telemetry...</div>
                ) : (
                    targets
                        .slice()
                        .sort((a, b) => b.analysis.priority_score - a.analysis.priority_score)
                        .map(target => (
                            <button
                                key={target.object.id}
                                type="button"
                                className={`threat-item priority-${target.analysis.priority_category} ${target.object.id === selectedId ? "active" : ""}`}
                                onClick={() => onSelect(target.object.id)}
                            >
                                <div className="threat-row">
                                    <span>ID {target.object.id}</span>
                                    <span>{target.analysis.priority_score.toFixed(1)}</span>
                                </div>
                                <div className="threat-name">{target.classification.predicted_class}</div>
                                <div className="threat-row subtle">
                                    <span>{target.analysis.priority_category}</span>
                                    <span>{formatConfidence(target.classification.confidence)}</span>
                                </div>
                            </button>
                        ))
                )}
            </div>
        </section>
    );
};

const ActionLog = ({ actions }) => {
    return (
        <section className="panel action-log-panel">
            <div className="panel-header">
                <div>
                    <p className="eyebrow">Operator Feed</p>
                    <h2>Recent Actions</h2>
                </div>
            </div>
            <div className="list-content">
                {actions.length === 0 ? (
                    <div className="empty-state">No manual actions sent.</div>
                ) : (
                    actions.map(action => (
                        <div key={action.id} className="action-log-item">
                            <div className="threat-row">
                                <strong>{action.action}</strong>
                                <span>{formatTime(action.timestamp)}</span>
                            </div>
                            <div className="threat-row subtle">
                                <span>Target ID {action.targetId}</span>
                                <span>{action.status}</span>
                            </div>
                        </div>
                    ))
                )}
            </div>
        </section>
    );
};

const InfoPanel = ({ target, onAction }) => {
    const [actionStatus, setActionStatus] = useState(null);
    const [isSubmitting, setIsSubmitting] = useState(false);

    useEffect(() => {
        setActionStatus(null);
        setIsSubmitting(false);
    }, [target?.object.id]);

    if (!target) {
        return (
            <section className="panel panel-right">
                <div className="panel-header">
                    <div>
                        <p className="eyebrow">Target Console</p>
                        <h2>System Idle</h2>
                    </div>
                </div>
                <div className="empty-state large">No target selected yet.</div>
            </section>
        );
    }

    const { object, classification, analysis, decision } = target;
    const allowEngage = analysis.priority_category === "Critical" || analysis.is_anomaly;

    const handleAction = async actionType => {
        setIsSubmitting(true);
        setActionStatus({ tone: "pending", message: `Dispatching ${actionType}...` });

        try {
            const res = await fetch("/api/countermeasure", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    action: actionType,
                    target_id: object.id,
                }),
            });

            const data = await res.json();
            const message = (data.message || "Action queued").toUpperCase();
            setActionStatus({ tone: "success", message });
            onAction({
                id: `${Date.now()}-${actionType}`,
                action: actionType,
                targetId: object.id,
                status: message,
                timestamp: new Date().toISOString(),
            });
        } catch (_error) {
            setActionStatus({ tone: "error", message: "ACTION FAILED" });
        } finally {
            setIsSubmitting(false);
        }
    };

    return (
        <section className="panel panel-right">
            <div className="panel-header">
                <div>
                    <p className="eyebrow">Target Console</p>
                    <h2>Target Analysis</h2>
                </div>
                <span className={`badge priority-badge priority-${analysis.priority_category}`}>
                    {analysis.priority_category}
                </span>
            </div>

            <div className="info-grid">
                <div className="metric-card">
                    <span className="label">Target ID</span>
                    <span className="value">{object.id}</span>
                </div>
                <div className="metric-card">
                    <span className="label">Confidence</span>
                    <span className="value">{formatConfidence(classification.confidence)}</span>
                </div>
                <div className="metric-card">
                    <span className="label">Range</span>
                    <span className="value">{object.distance.toFixed(0)} m</span>
                </div>
                <div className="metric-card">
                    <span className="label">Velocity</span>
                    <span className="value">{object.velocity.toFixed(0)} m/s</span>
                </div>
                <div className="metric-card">
                    <span className="label">Altitude</span>
                    <span className="value">{object.altitude.toFixed(0)} m</span>
                </div>
                <div className="metric-card">
                    <span className="label">Heading</span>
                    <span className="value">{object.heading.toFixed(1)} deg</span>
                </div>
            </div>

            <div className="summary-panel">
                <div className="data-row">
                    <span className="label">Classification</span>
                    <span className="value">{classification.predicted_class}</span>
                </div>
                <div className="data-row">
                    <span className="label">Threat Score</span>
                    <span className="value">{analysis.priority_score.toFixed(2)}</span>
                </div>
                <div className="data-row">
                    <span className="label">Anomaly</span>
                    <span className={`value ${analysis.is_anomaly ? "warning-text" : ""}`}>
                        {analysis.is_anomaly ? "Detected" : "Normal"}
                    </span>
                </div>
            </div>

            <div className={`action-box action-${decision.action.replace(/\s/g, "")}`}>
                {decision.action.toUpperCase()}
            </div>
            <p className="decision-copy">{decision.rationale}</p>

            <div className="factor-list">
                {analysis.factors.map(factor => (
                    <div key={factor} className="factor-item">
                        {factor}
                    </div>
                ))}
            </div>

            <div className="manual-override">
                <div className="manual-header">
                    <h3>Manual Override</h3>
                    <span>{isSubmitting ? "Sending..." : "Operator control"}</span>
                </div>
                <div className="button-stack">
                    <button
                        type="button"
                        className="control-button secondary"
                        onClick={() => handleAction("NOTIFY_COMMAND")}
                        disabled={isSubmitting}
                    >
                        Notify Command
                    </button>
                    <button
                        type="button"
                        className={`control-button danger ${!allowEngage ? "disabled-look" : ""}`}
                        onClick={() => handleAction("ENGAGE_COUNTER_MEASURES")}
                        disabled={isSubmitting || !allowEngage}
                        title={
                            allowEngage
                                ? "Trigger emergency countermeasures"
                                : "Available for critical threats or anomalies"
                        }
                    >
                        Engage Counter Measures
                    </button>
                </div>
                {actionStatus && (
                    <div className={`action-status ${actionStatus.tone}`}>
                        &gt; {actionStatus.message}
                    </div>
                )}
            </div>
        </section>
    );
};

const App = () => {
    const [targets, setTargets] = useState([]);
    const [selectedId, setSelectedId] = useState(null);
    const [actions, setActions] = useState([]);

    useEffect(() => {
        const interval = setInterval(async () => {
            try {
                const res = await fetch(API_URL);
                if (!res.ok) return;

                const data = await res.json();
                if (data.error || !data.object) return;

                setTargets(previous => {
                    const existingIdx = previous.findIndex(item => item.object.id === data.object.id);
                    const next = [...previous];

                    if (existingIdx >= 0) {
                        next[existingIdx] = data;
                    } else {
                        next.unshift(data);
                    }

                    return next.slice(0, MAX_HISTORY);
                });

                setSelectedId(currentSelected => {
                    if (!currentSelected) return data.object.id;
                    if (data.analysis.priority_category === "Critical") return data.object.id;
                    return currentSelected;
                });
            } catch (_error) {
                // Keep UI stable if polling fails temporarily.
            }
        }, 1000);

        return () => clearInterval(interval);
    }, []);

    const selectedTarget = targets.find(target => target.object.id === selectedId) || targets[0] || null;

    const handleActionLogged = action => {
        setActions(previous => [action, ...previous].slice(0, 8));
    };

    return (
        <div className="dashboard-shell">
            <header className="header">
                <div>
                    <p className="eyebrow">Autonomous Defence Decision Support System</p>
                    <h1>ADDSS Tactical Display</h1>
                </div>
                <div className="header-status">
                    <span className="status-dot" />
                    <span>System Online</span>
                </div>
            </header>

            <StatusStrip targets={targets} selectedTarget={selectedTarget} actions={actions} />

            <main className="dashboard-container">
                <ThreatList targets={targets} selectedId={selectedId} onSelect={setSelectedId} />
                <RadarScope targets={targets} selectedId={selectedId} onSelect={setSelectedId} />
                <div className="right-column">
                    <InfoPanel target={selectedTarget} onAction={handleActionLogged} />
                    <ActionLog actions={actions} />
                </div>
            </main>
        </div>
    );
};

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(<App />);
