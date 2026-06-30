/* Clarity frontend logic — talks to the FastAPI backend. */

const API = "";

const el = (id) => document.getElementById(id);
const chat = el("chat");
const emptyState = el("empty-state");
const tickerSelect = el("ticker-select");
const companyList = el("company-list");

let activeTicker = "";

/* ---------- Helpers ---------- */
function escapeHtml(str) {
  const d = document.createElement("div");
  d.textContent = str;
  return d.innerHTML;
}

// Minimal, safe markdown: escape first, then render **bold**, `code`,
// bullet lists, citations [n], and paragraphs.
function renderAnswer(text) {
  let html = escapeHtml(text);
  html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  html = html.replace(/`([^`]+?)`/g, "<code>$1</code>");
  // Citations like [1] or [1, 2] -> clickable chips
  html = html.replace(/\[(\d+(?:\s*,\s*\d+)*)\]/g, (m, nums) =>
    nums
      .split(",")
      .map((n) => {
        const num = n.trim();
        return `<a class="cite" data-src="${num}">${num}</a>`;
      })
      .join("")
  );

  // Lists + paragraphs
  const lines = html.split("\n").map((l) => l.trim()).filter(Boolean);
  let out = "";
  let inList = false;
  for (const line of lines) {
    if (/^[-*•]\s+/.test(line)) {
      if (!inList) { out += "<ul>"; inList = true; }
      out += `<li>${line.replace(/^[-*•]\s+/, "")}</li>`;
    } else {
      if (inList) { out += "</ul>"; inList = false; }
      out += `<p>${line}</p>`;
    }
  }
  if (inList) out += "</ul>";
  return out;
}

function addUserMessage(text) {
  emptyState?.remove();
  const div = document.createElement("div");
  div.className = "msg user";
  div.innerHTML = `<div class="bubble">${escapeHtml(text)}</div>`;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
}

function addTyping() {
  const div = document.createElement("div");
  div.className = "msg bot";
  div.id = "typing-msg";
  div.innerHTML = `<div class="bubble"><div class="typing"><span></span><span></span><span></span></div></div>`;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

function renderSources(sources) {
  if (!sources?.length) return "";
  const cards = sources
    .map(
      (s) => `
      <div class="source-card" id="source-${s.n}">
        <div class="src-head">
          <span class="src-n">${s.n}</span>
          <span class="src-cite">${escapeHtml(s.citation)}</span>
          ${s.source_url ? `<a href="${s.source_url}" target="_blank" rel="noopener">View filing ↗</a>` : ""}
        </div>
        <div class="src-excerpt">${escapeHtml(s.excerpt)}…</div>
      </div>`
    )
    .join("");
  return `<div class="sources"><div class="sources-title">Sources</div>${cards}</div>`;
}

function addBotMessage(data) {
  const typing = el("typing-msg");
  if (typing) typing.remove();

  const div = document.createElement("div");
  div.className = "msg bot";

  const onDemand = data.used_on_demand_ingestion
    ? `<div class="ondemand-note">⚡ Fetched &amp; indexed this company on demand for your question.</div>`
    : "";

  div.innerHTML = `
    <div class="bubble">${renderAnswer(data.answer)}</div>
    ${onDemand}
    ${renderSources(data.sources)}
    <div class="msg-meta">Model: ${escapeHtml(data.model || "")}</div>
  `;
  chat.appendChild(div);

  // Wire citation chips to scroll/flash their source card.
  div.querySelectorAll(".cite").forEach((c) => {
    c.addEventListener("click", () => {
      const card = div.querySelector(`#source-${c.dataset.src}`);
      if (card) {
        card.scrollIntoView({ behavior: "smooth", block: "center" });
        card.classList.remove("flash");
        void card.offsetWidth;
        card.classList.add("flash");
      }
    });
  });

  chat.scrollTop = chat.scrollHeight;
}

/* ---------- API calls ---------- */
async function checkHealth() {
  try {
    const r = await fetch(`${API}/api/health`);
    const d = await r.json();
    el("status-dot").className = "status-dot " + (d.groq_key_set ? "ok" : "err");
    el("status-text").textContent = d.groq_key_set
      ? "Connected"
      : "Set GROQ_API_KEY in .env";
    el("model-badge").textContent = d.model || "—";
  } catch {
    el("status-dot").className = "status-dot err";
    el("status-text").textContent = "Backend offline";
  }
}

async function loadCompanies() {
  try {
    const r = await fetch(`${API}/api/companies`);
    const d = await r.json();

    // Dropdown: only indexed tickers are queryable.
    tickerSelect.innerHTML = '<option value="">All indexed companies</option>';
    d.indexed.forEach((t) => {
      const o = document.createElement("option");
      o.value = t; o.textContent = t;
      tickerSelect.appendChild(o);
    });

    // List shows curated companies + indexed status.
    companyList.innerHTML = "";
    const seen = new Set();
    d.curated.forEach((c) => {
      seen.add(c.ticker);
      companyList.appendChild(companyItem(c.ticker, c.name, c.indexed));
    });
    d.indexed.forEach((t) => {
      if (!seen.has(t)) companyList.appendChild(companyItem(t, t, true));
    });
  } catch {
    /* backend offline; ignore */
  }
}

function companyItem(ticker, name, indexed) {
  const li = document.createElement("li");
  if (ticker === activeTicker) li.classList.add("active");
  li.innerHTML = `<span class="tk">${ticker}</span>
    <span class="badge ${indexed ? "" : "off"}">${indexed ? "indexed" : "not indexed"}</span>`;
  li.title = name;
  li.addEventListener("click", () => {
    if (!indexed) {
      el("ingest-ticker").value = ticker;
      return;
    }
    activeTicker = ticker === activeTicker ? "" : ticker;
    tickerSelect.value = activeTicker;
    syncScope();
    loadCompanies();
  });
  return li;
}

function syncScope() {
  el("active-scope").textContent = activeTicker
    ? `Asking about ${activeTicker}`
    : "Ask about any indexed filing";
}

async function ingestCompany() {
  const ticker = el("ingest-ticker").value.trim().toUpperCase();
  const status = el("ingest-status");
  if (!ticker) return;

  el("ingest-btn").disabled = true;
  status.className = "ingest-status work";
  status.textContent = `Fetching ${ticker} from SEC EDGAR…`;

  try {
    const r = await fetch(`${API}/api/ingest`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ticker, form: "10-K" }),
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "Ingestion failed");
    status.className = "ingest-status ok";
    status.textContent = `✓ Indexed ${d.ticker} ${d.form} (${d.chunks_indexed} chunks)`;
    el("ingest-ticker").value = "";
    await loadCompanies();
  } catch (e) {
    status.className = "ingest-status err";
    status.textContent = `✗ ${e.message}`;
  } finally {
    el("ingest-btn").disabled = false;
  }
}

async function askQuestion(question) {
  addUserMessage(question);
  addTyping();
  el("ask-btn").disabled = true;

  try {
    const r = await fetch(`${API}/api/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        ticker: activeTicker || null,
      }),
    });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || "Request failed");
    addBotMessage(d);
    loadCompanies(); // an on-demand ingest may have added a company
  } catch (e) {
    addBotMessage({
      answer: `Something went wrong: ${e.message}`,
      sources: [],
      model: "",
    });
  } finally {
    el("ask-btn").disabled = false;
  }
}

/* ---------- Events ---------- */
el("ask-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = el("question-input");
  const q = input.value.trim();
  if (!q) return;
  input.value = "";
  askQuestion(q);
});

el("ingest-btn").addEventListener("click", ingestCompany);
el("ingest-ticker").addEventListener("keydown", (e) => {
  if (e.key === "Enter") ingestCompany();
});

tickerSelect.addEventListener("change", () => {
  activeTicker = tickerSelect.value;
  syncScope();
  loadCompanies();
});

el("suggestions")?.addEventListener("click", (e) => {
  const btn = e.target.closest(".suggestion");
  if (btn) askQuestion(btn.dataset.q);
});

/* ---------- Init ---------- */
checkHealth();
loadCompanies();
setInterval(checkHealth, 30000);
