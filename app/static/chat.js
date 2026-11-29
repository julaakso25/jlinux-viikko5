"use strict";
const messages = document.querySelector("#messages");
const statusLine = document.querySelector("#status");
const form = document.querySelector("#chat-form");
const input = document.querySelector("#message");
const send = document.querySelector("#send");
const reset = document.querySelector("#new-chat");
let csrf = "";

function render(items) {
  messages.replaceChildren();
  if (!items.length) {
    const empty = document.createElement("p");
    empty.className = "empty";
    empty.textContent = "Aloita keskustelu lähettämällä viesti.";
    messages.append(empty);
  }
  for (const item of items) {
    const article = document.createElement("article");
    article.className = item.role === "user" ? "message user" : "message assistant";
    const title = document.createElement("strong");
    title.textContent = item.role === "user" ? "Sinä" : "Paikallinen malli";
    const text = document.createElement("p");
    text.textContent = item.content;
    article.append(title, text);
    messages.append(article);
  }
  messages.scrollTop = messages.scrollHeight;
}

async function api(path, body) {
  const response = await fetch(`/viikko5/api/${path}`, {
    method: body === undefined ? "GET" : "POST",
    credentials: "same-origin",
    headers: {"Content-Type": "application/json", "X-CSRF-Token": csrf},
    body: body === undefined ? undefined : JSON.stringify(body)
  });
  let data;
  try { data = await response.json(); }
  catch { throw new Error("Palvelin ei vastannut normaalisti. Päivitä sivu ja yritä uudelleen."); }
  if (!response.ok) throw new Error(data.error || "Pyyntö epäonnistui.");
  if (data.csrf) csrf = data.csrf;
  render(data.messages);
}

function busy(value) {
  send.disabled = value;
  reset.disabled = value;
  input.disabled = value;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) return;
  busy(true);
  statusLine.textContent = "Malli vastaa… Ensimmäinen vastaus voi kestää tavallista kauemmin.";
  try { await api("chat", {message}); input.value = ""; statusLine.textContent = ""; }
  catch (error) { statusLine.textContent = error.message; }
  finally { busy(false); input.focus(); }
});

reset.addEventListener("click", async () => {
  busy(true);
  try { await api("new", {}); statusLine.textContent = "Uusi keskustelu aloitettu."; }
  catch (error) { statusLine.textContent = error.message; }
  finally { busy(false); }
});

busy(true);
api("messages").then(() => { statusLine.textContent = ""; busy(false); })
  .catch((error) => { statusLine.textContent = `${error.message} Päivitä sivu.`; });

