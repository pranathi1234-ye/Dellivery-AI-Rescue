
import { useEffect, useMemo, useState, lazy, Suspense } from "react";
const NdrChart = lazy(() => import("./NdrChart.jsx"));
import {
  Activity,
  ArrowUpRight,
  BarChart3,
  CheckCircle2,
  ChevronRight,
  Clock3,
  LayoutDashboard,
  Menu,
  MessageCircle,
  Package,
  RefreshCw,
  Search,
  Send,
  ShieldCheck,
  Truck,
  Users,
  X
} from "lucide-react";
import "./App.css";

const API = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8001";

const navigation = [
  { id: "dashboard", label: "Dashboard", icon: LayoutDashboard },
  { id: "shipments", label: "Shipments", icon: Package },
  { id: "conversations", label: "Conversations", icon: MessageCircle },
  { id: "operations", label: "Operations", icon: Activity },
  { id: "analytics", label: "Analytics", icon: BarChart3 }
];

function getAwb(item) {
  return item.awb || item.AWB || item.tracking_id || item.shipment_id || "";
}

function getCustomer(item) {
  return (
    item.customer?.name ||
    item.customer_name ||
    item.customerName ||
    item.name ||
    "Customer"
  );
}

function getBrand(item) {
  return item.brand || item.brand_name || item.merchant_name || "Brand";
}

function getReason(item) {
  return (
    item.reason_code ||
    item.reason ||
    item.ndr_reason ||
    item.failure_reason ||
    "Delivery attempt failed"
  );
}

function getStatus(item) {
  return item.status || item.ndr_status || "Open";
}

async function apiRequest(path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 120000);
  let response;

  try {
    response = await fetch(`${API}${path}`, {
      ...options,
      credentials: "include",
      signal: controller.signal,
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {})
      }
    });
  } catch (error) {
    if (error.name === "AbortError") {
      throw new Error("The backend request timed out after 120 seconds. Please check the backend.");
    }
    throw new Error("Cannot reach the backend. Check that it is running, then retry.");
  } finally {
    clearTimeout(timeout);
  }

  const body = await response.json().catch(() => ({}));

  if (!response.ok) {
    const error = new Error(body.detail || `Request failed with status ${response.status}`);
    error.backendReachable = true;
    throw error;
  }

  return body;
}

function StatCard({ label, value, note, icon: Icon, trend }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <span className="stat-icon"><Icon size={19} /></span>
      </div>
      <div className="stat-value">{value}</div>
      <div className="stat-note">
        {trend && <ArrowUpRight size={15} />}
        {note}
      </div>
    </div>
  );
}

function EmptyState({ icon: Icon, title, description }) {
  return (
    <div className="empty-state">
      <div className="empty-icon"><Icon size={27} /></div>
      <h3>{title}</h3>
      <p>{description}</p>
    </div>
  );
}

function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const [shipments, setShipments] = useState([]);
  const [conversations, setConversations] = useState([]);
  const [selectedConversation, setSelectedConversation] = useState(null);
  const [messages, setMessages] = useState([]);
  const [messageText, setMessageText] = useState("");
  const [operatorAuthenticated, setOperatorAuthenticated] = useState(false);
  const [operatorKey, setOperatorKey] = useState("");
  const [brands, setBrands] = useState([]);
  const [analytics, setAnalytics] = useState(null);
  const [brandDraft, setBrandDraft] = useState({ id: "", display_name: "", default_language: "en", enabled: true });
  const [searchText, setSearchText] = useState("");
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [backendConnected, setBackendConnected] = useState(false);
  const [chatLoading, setChatLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  useEffect(() => {
    apiRequest("/api/operator/session")
      .then((result) => setOperatorAuthenticated(result.authenticated))
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (activePage === "analytics") {
      apiRequest("/api/analytics")
        .then(setAnalytics)
        .catch((err) => setError(err.message));
    }

    if (activePage === "operations") {
      apiRequest("/api/brands")
        .then((data) => setBrands(data.items || []))
        .catch((err) => setError(err.message));
    }
  }, [activePage]);

  const loginOperator = async (event) => {
    event.preventDefault();

    try {
      await apiRequest("/api/operator/login", {
        method: "POST",
        body: JSON.stringify({ api_key: operatorKey })
      });

      setOperatorAuthenticated(true);
      setOperatorKey("");
      setError("");
    } catch (err) {
      setError(err.message);
    }
  };

  const saveBrand = async (event) => {
    event.preventDefault();

    try {
      await apiRequest(`/api/brands/${encodeURIComponent(brandDraft.id)}`, {
        method: "PUT",
        body: JSON.stringify(brandDraft)
      });

      const data = await apiRequest("/api/brands");
      setBrands(data.items || []);

      setBrandDraft({
        id: "",
        display_name: "",
        default_language: "en",
        enabled: true
      });
    } catch (err) {
      setError(err.message);
    }
  };

  const loadData = async () => {
    setLoading(true);
    setError("");

    try {
      const [shipmentResult, conversationResult] = await Promise.allSettled([
        apiRequest("/api/ndr"),
        apiRequest("/api/conversations")
      ]);

      setBackendConnected(
        [shipmentResult, conversationResult].some(
          (result) =>
            result.status === "fulfilled" ||
            result.reason?.backendReachable
        )
      );

      if (shipmentResult.status === "fulfilled") {
        setShipments(
          Array.isArray(shipmentResult.value.items)
            ? shipmentResult.value.items
            : []
        );
      } else {
        setShipments([]);
        setError(
          shipmentResult.reason.message || "Unable to load shipments."
        );
      }

      if (conversationResult.status === "fulfilled") {
        setConversations(
          Array.isArray(conversationResult.value.items)
            ? conversationResult.value.items
            : []
        );
      } else {
        setConversations([]);

        if (shipmentResult.status === "fulfilled") {
          setError(
            conversationResult.reason.message ||
            "Unable to load conversations."
          );
        }
      }
    } catch (err) {
      setError(err.message || "Unable to connect to the backend.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadData();
    }, 0);

    return () => window.clearTimeout(timer);
  }, []);

  const filteredShipments = useMemo(() => {
    return shipments.filter((item) => {
      const searchable = [
        getAwb(item),
        getCustomer(item),
        getBrand(item),
        getReason(item)
      ].join(" ").toLowerCase();

      const matchesSearch = searchable.includes(searchText.toLowerCase());

      const matchesFilter =
        filter === "all" ||
        getStatus(item).toLowerCase().includes(filter);

      return matchesSearch && matchesFilter;
    });
  }, [shipments, searchText, filter]);

  const openConversation = async (conversation) => {
    setSelectedConversation(conversation);
    setMessages([]);
    setChatLoading(true);
    setError("");

    try {
      const result = await apiRequest(
        `/api/conversations/${conversation.conversation_id}`
      );

      setSelectedConversation({
        ...conversation,
        events: result.events || []
      });

      setMessages(
        (result.messages || []).map((message, index) => ({
          id: `${conversation.conversation_id}-${index}`,
          text: message.text,
          sender:
            message.sender === "customer"
              ? "customer"
              : message.sender === "operator"
              ? "operator"
              : "ai"
        }))
      );
    } catch (err) {
      setError(err.message);
    } finally {
      setChatLoading(false);
    }
  };

  const startConversation = async (awb) => {
    if (!awb) {
      setError("Please select a shipment first.");
      return;
    }

    setChatLoading(true);
    setError("");

    try {
      const result = await apiRequest("/api/conversations", {
        method: "POST",
        body: JSON.stringify({ awb })
      });

      const newConversation = {
        conversation_id: result.conversation_id,
        awb: result.awb || awb,
        status: "active",
        message_count: result.messages?.length || 0,
        last_message: result.messages?.at(-1)?.text || ""
      };

      setSelectedConversation(newConversation);

      setMessages(
        (result.messages || []).map((message, index) => ({
          id: `initial-${index}`,
          text: message.text,
          sender: "ai"
        }))
      );

      await refreshConversations();
      setActivePage("conversations");
    } catch (err) {
      setError(err.message || "Unable to start the conversation.");
    } finally {
      setChatLoading(false);
    }
  };

  const refreshConversations = async () => {
    try {
      const data = await apiRequest("/api/conversations");
      setConversations(Array.isArray(data.items) ? data.items : []);
    } catch (err) {
      setError(err.message);
    }
  };

  const toggleTakeover = async () => {
    if (!operatorAuthenticated) {
      setError("Operator login is required for takeover.");
      return;
    }

    if (!selectedConversation) return;

    const enabled = selectedConversation.status !== "human_takeover";

    try {
      const result = await apiRequest(
        `/api/conversations/${selectedConversation.conversation_id}/takeover`,
        {
          method: "POST",
          body: JSON.stringify({ enabled })
        }
      );

      const details = await apiRequest(
        `/api/conversations/${selectedConversation.conversation_id}`
      );

      setSelectedConversation((previous) => ({
        ...previous,
        status: result.status,
        events: details.events || previous.events
      }));

      await refreshConversations();
    } catch (err) {
      setError(err.message || "Unable to update conversation assignment.");
    }
  };

  const sendMessage = async (event) => {
    event.preventDefault();

    const text = messageText.trim();

    if (!text || !selectedConversation || sending) return;

    const conversationId = selectedConversation.conversation_id;

    if (selectedConversation.status !== "human_takeover") {
      setMessages((previous) => [
        ...previous,
        {
          id: `customer-${Date.now()}`,
          text,
          sender: "customer"
        }
      ]);
    }

    setMessageText("");
    setSending(true);
    setError("");

    try {
      const operatorMode =
        selectedConversation.status === "human_takeover";

      const result = await apiRequest(
        `/api/conversations/${conversationId}/${operatorMode ? "operator-messages" : "messages"}`,
        {
          method: "POST",
          body: JSON.stringify({ text })
        }
      );

      const details = await apiRequest(
        `/api/conversations/${conversationId}`
      );

      const replies = (result.messages || []).map((message, index) => ({
        id: `ai-${Date.now()}-${index}`,
        text: message.text,
        sender: operatorMode ? "operator" : "ai"
      }));

      setMessages((previous) => [...previous, ...replies]);

      setSelectedConversation((previous) => ({
        ...previous,
        status: result.status || previous.status,
        events: details.events || previous.events
      }));

      await refreshConversations();
    } catch (err) {
      setError(err.message || "Unable to send the message.");
    } finally {
      setSending(false);
    }
  };

  const activeCount = shipments.filter(
    (item) =>
      !["closed", "resolved", "delivered"].includes(
        getStatus(item).toLowerCase()
      )
  ).length;

  const resolvedCount = conversations.filter(
    (item) => item.status === "resolved"
  ).length;

  const reasonData = useMemo(() => {
    const counts = {};

    shipments.forEach((item) => {
      const reason = getReason(item);
      counts[reason] = (counts[reason] || 0) + 1;
    });

    return Object.entries(counts).map(([name, value]) => ({
      name,
      value
    }));
  }, [shipments]);

  const currentPage = navigation.find(
    (item) => item.id === activePage
  );

  return (
    <div className="app-shell">
      <header className="top-nav">
        <div className="brand">
          <div className="brand-mark"><Truck size={22} /></div>
          <div>
            <div className="brand-name">Dellivery<span>AI</span></div>
            <div className="brand-subtitle">RESCUE PLATFORM</div>
          </div>
        </div>

        <button
          className="mobile-menu-button"
          onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
          aria-label="Toggle navigation"
        >
          {mobileMenuOpen ? <X /> : <Menu />}
        </button>

        <nav className={`nav-links ${mobileMenuOpen ? "nav-open" : ""}`}>
          {navigation.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              className={`nav-link ${activePage === id ? "active" : ""}`}
              onClick={() => {
                setActivePage(id);
                setMobileMenuOpen(false);
              }}
            >
              <Icon size={17} />
              {label}
            </button>
          ))}
        </nav>

        <button
          className="refresh-button"
          onClick={loadData}
          disabled={loading}
        >
          <RefreshCw size={16} className={loading ? "spin" : ""} />
          <span>Refresh</span>
        </button>

        {operatorAuthenticated && (
          <button
            className="text-button"
            onClick={async () => {
              await apiRequest("/api/operator/logout", {
                method: "POST"
              });
              setOperatorAuthenticated(false);
            }}
          >
            Operator logout
          </button>
        )}
      </header>

      <section className="hero">
        <div className="hero-decoration hero-circle-one" />
        <div className="hero-decoration hero-circle-two" />

        <div className="hero-content">
          <div className="hero-eyebrow">
            <span className="live-dot" />
            INTELLIGENT DELIVERY RECOVERY
          </div>

          <h1>
            Save every delivery.
            <br />
            <span>Rescue every opportunity.</span>
          </h1>

          <p>
            Turn failed delivery attempts into successful deliveries with
            intelligent, customer-friendly conversations.
          </p>

          <div className="hero-meta">
            <span><ShieldCheck size={16} /> AI-powered recovery</span>
            <span><Activity size={16} /> Live TMS connection</span>
          </div>
        </div>
      </section>

      <main className="main-content">
        {!operatorAuthenticated && (
          <form className="operator-login" onSubmit={loginOperator}>
            <label>
              Operator sign in
              <input
                type="password"
                autoComplete="current-password"
                value={operatorKey}
                onChange={(e) => setOperatorKey(e.target.value)}
                placeholder="Operator access key"
              />
            </label>
            <button type="submit" disabled={!operatorKey}>
              Sign in
            </button>
          </form>
        )}

        {error && (
          <div className="alert-error" role="alert">
            <span>{error}</span>
            <button onClick={loadData}>Retry</button>
            <button onClick={() => setError("")}>
              <X size={16} />
            </button>
          </div>
        )}

        <div className="page-heading">
          <div>
            <div className="eyebrow">
              WORKSPACE / {currentPage?.label.toUpperCase()}
            </div>
            <h2>{currentPage?.label || "Dashboard"}</h2>
            <p>
              Monitor delivery exceptions and recover failed shipments.
            </p>
          </div>

          <div className="connection-status">
            <span className="live-dot" />
            {loading
              ? "Connecting..."
              : backendConnected
              ? "Backend connected"
              : "Backend unavailable"}
          </div>
        </div>

        {activePage === "dashboard" && (
          <>
            <section className="stats-grid">
              <StatCard
                label="Total NDR shipments"
                value={loading ? "—" : shipments.length}
                note="Live TMS shipment records"
                icon={Package}
              />

              <StatCard
                label="Open exceptions"
                value={loading ? "—" : activeCount}
                note="Require customer action"
                icon={Clock3}
              />

              <StatCard
                label="Conversations"
                value={loading ? "—" : conversations.length}
                note="Started by rescue platform"
                icon={MessageCircle}
              />

              <StatCard
                label="Resolved"
                value={loading ? "—" : resolvedCount}
                note="Confirmed outcomes"
                icon={CheckCircle2}
                trend={resolvedCount > 0}
              />
            </section>

            <section className="dashboard-grid">
              <Suspense
                fallback={
                  <div className="panel chart-panel">
                    Loading chart…
                  </div>
                }
              >
                <NdrChart data={reasonData} />
              </Suspense>

              <div className="panel quick-panel">
                <div className="panel-heading">
                  <div>
                    <h3>Quick actions</h3>
                    <p>Move your recovery workflow forward</p>
                  </div>
                </div>

                <button
                  className="quick-action"
                  onClick={() => setActivePage("shipments")}
                >
                  <span className="quick-action-icon">
                    <Package size={19} />
                  </span>
                  <span>
                    <strong>View shipments</strong>
                    <small>Explore failed deliveries</small>
                  </span>
                  <ChevronRight size={18} />
                </button>

                <button
                  className="quick-action"
                  onClick={() => setActivePage("conversations")}
                >
                  <span className="quick-action-icon">
                    <MessageCircle size={19} />
                  </span>
                  <span>
                    <strong>Open conversations</strong>
                    <small>Manage customer chats</small>
                  </span>
                  <ChevronRight size={18} />
                </button>

                <button
                  className="quick-action"
                  onClick={loadData}
                >
                  <span className="quick-action-icon">
                    <RefreshCw size={19} />
                  </span>
                  <span>
                    <strong>Sync TMS data</strong>
                    <small>Refresh latest shipment records</small>
                  </span>
                  <ChevronRight size={18} />
                </button>

                <div className="quick-note">
                  <ShieldCheck size={18} />
                  Customer updates are handled through the backend API.
                </div>
              </div>
            </section>

            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h3>Recent shipments</h3>
                  <p>Latest records returned by your TMS sandbox</p>
                </div>

                <button
                  className="text-button"
                  onClick={() => setActivePage("shipments")}
                >
                  View all <ChevronRight size={15} />
                </button>
              </div>

              <ShipmentTable
                items={shipments.slice(0, 5)}
                onStart={startConversation}
                loading={loading}
              />
            </section>
          </>
        )}

        {activePage === "shipments" && (
          <section className="panel">
            <div className="panel-heading shipment-heading">
              <div>
                <h3>Shipment exceptions</h3>
                <p>
                  Review NDR records and start a rescue conversation.
                </p>
              </div>

              <span className="count-pill">
                {shipments.length} records
              </span>
            </div>

            <div className="table-tools">
              <div className="search-box">
                <Search size={17} />
                <input
                  value={searchText}
                  onChange={(event) => setSearchText(event.target.value)}
                  placeholder="Search AWB, customer or brand..."
                />
              </div>

              <select
                value={filter}
                onChange={(event) => setFilter(event.target.value)}
              >
                <option value="all">All statuses</option>
                <option value="open">Open</option>
                <option value="pending">Pending</option>
                <option value="resolved">Resolved</option>
              </select>
            </div>

            <ShipmentTable
              items={filteredShipments}
              onStart={startConversation}
              loading={loading}
            />
          </section>
        )}

        {activePage === "conversations" && (
          <section className="conversation-layout">
            <div className="panel inbox-panel">
              <div className="inbox-heading">
                <div>
                  <h3>Customer inbox</h3>
                  <p>{conversations.length} conversations</p>
                </div>

                <button
                  className="icon-button"
                  onClick={refreshConversations}
                >
                  <RefreshCw size={17} />
                </button>
              </div>

              <div className="inbox-search">
                <Search size={16} />
                <input
                  placeholder="Search conversations..."
                  value={searchText}
                  onChange={(event) => setSearchText(event.target.value)}
                />
              </div>

              <div className="inbox-list">
                {conversations
                  .filter((item) =>
                    `${item.awb} ${item.customer_name || ""}`
                      .toLowerCase()
                      .includes(searchText.toLowerCase())
                  )
                  .map((item) => (
                    <button
                      className={`inbox-item ${
                        selectedConversation?.conversation_id ===
                        item.conversation_id
                          ? "selected"
                          : ""
                      }`}
                      key={item.conversation_id}
                      onClick={() => openConversation(item)}
                    >
                      <div className="avatar">
                        {(item.customer_name || "C")
                          .charAt(0)
                          .toUpperCase()}
                      </div>

                      <div className="inbox-item-content">
                        <div className="inbox-item-top">
                          <strong>
                            {item.customer_name || item.awb}
                          </strong>
                          <span>{item.status || "active"}</span>
                        </div>

                        <small>{item.awb}</small>
                        <p>
                          {item.last_message || "Conversation started"}
                        </p>
                      </div>
                    </button>
                  ))}

                {!conversations.length && (
                  <EmptyState
                    icon={MessageCircle}
                    title="No conversations yet"
                    description="Start a conversation from the shipments page."
                  />
                )}
              </div>
            </div>

            <div className="panel chat-panel">
              {selectedConversation ? (
                <>
                  <div className="chat-header">
                    <div className="chat-person">
                      <div className="avatar large">C</div>
                      <div>
                        <h3>Customer conversation</h3>
                        <p>{selectedConversation.awb}</p>
                      </div>
                    </div>

                    <span className="status-pill">
                      {selectedConversation.status || "active"}
                    </span>

                    <button
                      className="text-button"
                      onClick={toggleTakeover}
                    >
                      {selectedConversation.status === "human_takeover"
                        ? "Resume automation"
                        : "Take over"}
                    </button>
                  </div>

                  {selectedConversation.events?.length > 0 && (
                    <div
                      className="conversation-timeline"
                      aria-label="Conversation timeline"
                    >
                      {selectedConversation.events.map((event, index) => (
                        <div key={`${event.timestamp}-${index}`}>
                          <strong>
                            {event.type.replaceAll("_", " ")}
                          </strong>
                          <small>{event.description}</small>
                        </div>
                      ))}
                    </div>
                  )}

                  <div className="chat-messages">
                    {chatLoading ? (
                      <div className="chat-placeholder">
                        Loading conversation...
                      </div>
                    ) : messages.length ? (
                      messages.map((message) => (
                        <div
                          key={message.id}
                          className={`message-row ${
                            message.sender === "customer"
                              ? "from-customer"
                              : "from-ai"
                          }`}
                        >
                          <div className="message-bubble">
                            <p>{message.text}</p>
                            <small>
                              {message.sender === "customer"
                                ? "Customer"
                                : message.sender === "operator"
                                ? "Operator"
                                : "AI Assistant"}
                            </small>
                          </div>
                        </div>
                      ))
                    ) : (
                      <div className="chat-placeholder">
                        <MessageCircle size={27} />
                        <strong>
                          Conversation history isn't available here yet.
                        </strong>
                        <span>
                          Start a new conversation from Shipments to see its
                          opening message and reply.
                        </span>
                      </div>
                    )}

                    {sending && (
                      <div className="typing-indicator">
                        AI is responding...
                      </div>
                    )}
                  </div>

                  <form className="chat-compose" onSubmit={sendMessage}>
                    <input
                      value={messageText}
                      onChange={(event) =>
                        setMessageText(event.target.value)
                      }
                      placeholder="Type a customer message..."
                      maxLength={2000}
                    />

                    <button
                      type="submit"
                      disabled={!messageText.trim() || sending}
                    >
                      <Send size={17} />
                      Send
                    </button>
                  </form>
                </>
              ) : (
                <EmptyState
                  icon={MessageCircle}
                  title="Select a conversation"
                  description="Choose a conversation from your inbox, or start one from the Shipments page."
                />
              )}
            </div>
          </section>
        )}

        {activePage === "operations" && (
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Operations overview</h3>
                <p>Monitor rescue activity and customer outcomes.</p>
              </div>
            </div>

            <div className="operations-grid">
              <div className="operation-card">
                <Users size={22} />
                <strong>{conversations.length}</strong>
                <span>Conversations started</span>
              </div>

              <div className="operation-card">
                <CheckCircle2 size={22} />
                <strong>{resolvedCount}</strong>
                <span>Resolved conversations</span>
              </div>

              <div className="operation-card">
                <Truck size={22} />
                <strong>{activeCount}</strong>
                <span>Open NDR shipments</span>
              </div>
            </div>

            <form className="brand-form" onSubmit={saveBrand}>
              <h3>Brand configuration</h3>

              <input
                required
                pattern="[A-Za-z0-9_-]+"
                placeholder="Brand ID"
                value={brandDraft.id}
                onChange={(e) =>
                  setBrandDraft({ ...brandDraft, id: e.target.value })
                }
              />

              <input
                required
                placeholder="Brand name"
                value={brandDraft.display_name}
                onChange={(e) =>
                  setBrandDraft({
                    ...brandDraft,
                    display_name: e.target.value
                  })
                }
              />

              <select
                value={brandDraft.default_language}
                onChange={(e) =>
                  setBrandDraft({
                    ...brandDraft,
                    default_language: e.target.value
                  })
                }
              >
                <option value="en">English</option>
                <option value="hi">Hindi</option>
                <option value="ta">Tamil</option>
              </select>

              <button disabled={!operatorAuthenticated}>
                Save brand
              </button>

              {!operatorAuthenticated && (
                <small>
                  Sign in as an operator to manage brands and take over
                  conversations.
                </small>
              )}

              <ul>
                {brands.map((brand) => (
                  <li key={brand.id}>
                    {brand.display_name} · {brand.default_language} ·{" "}
                    {brand.enabled ? "Enabled" : "Disabled"}
                  </li>
                ))}
              </ul>
            </form>
          </section>
        )}

        {activePage === "analytics" && (
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Rescue analytics</h3>
                <p>
                  Current metrics based on the data available from your
                  backend.
                </p>
              </div>
            </div>

            <div className="operations-grid">
              <div className="operation-card">
                <Package size={22} />
                <strong>{shipments.length}</strong>
                <span>NDR records loaded</span>
              </div>

              <div className="operation-card">
                <MessageCircle size={22} />
                <strong>{conversations.length}</strong>
                <span>Conversations created</span>
              </div>

              <div className="operation-card">
                <CheckCircle2 size={22} />
                <strong>{resolvedCount}</strong>
                <span>Resolved conversations</span>
              </div>
            </div>

            <div className="operations-grid">
              <div className="operation-card">
                <strong>{analytics?.pending ?? "—"}</strong>
                <span>Pending</span>
              </div>

              <div className="operation-card">
                <strong>{analytics?.rto ?? "—"}</strong>
                <span>RTO requests</span>
              </div>

              <div className="operation-card">
                <strong>
                  {analytics?.rescue_rate == null
                    ? "—"
                    : `${(analytics.rescue_rate * 100).toFixed(1)}%`}
                </strong>
                <span>Confirmed resolution rate</span>
              </div>
            </div>
          </section>
        )}

        <footer className="footer">
          <span>© 2026 Dellivery AI Rescue</span>
          <span>
            <ShieldCheck size={14} />
            Built for smarter delivery recovery
          </span>
        </footer>
      </main>
    </div>
  );
}

function ShipmentTable({ items, onStart, loading }) {
  if (loading) {
    return (
      <div className="table-message">
        Loading shipment records...
      </div>
    );
  }

  if (!items.length) {
    return (
      <EmptyState
        icon={Package}
        title="No shipments found"
        description="There are no shipment records matching this view."
      />
    );
  }

  return (
    <div className="table-scroll">
      <table className="shipment-table">
        <thead>
          <tr>
            <th>Shipment / AWB</th>
            <th>Customer</th>
            <th>Brand</th>
            <th>Failure reason</th>
            <th>Status</th>
            <th>Action</th>
          </tr>
        </thead>

        <tbody>
          {items.map((item, index) => (
            <tr key={getAwb(item) || index}>
              <td>
                <strong>{getAwb(item) || "—"}</strong>
                <small>{item.ndr_id || item.ndr_number || ""}</small>
              </td>

              <td>{getCustomer(item)}</td>
              <td>{getBrand(item)}</td>
              <td>{getReason(item).replaceAll("_", " ")}</td>

              <td>
                <span className="table-status">
                  {getStatus(item)}
                </span>
              </td>

              <td>
                <button
                  className="start-button"
                  onClick={() => onStart(getAwb(item))}
                  disabled={!getAwb(item)}
                >
                  Rescue <ChevronRight size={14} />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default App;
