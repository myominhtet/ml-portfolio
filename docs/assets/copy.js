for (const code of document.querySelectorAll(".text pre > code")) {
  const tools = document.createElement("div");
  tools.className = "code-tools";
  tools.innerHTML = `<span class="code-language"></span>
    <span role="status"></span>
    <button class="copy-code" type="button">Copy</button>`;
  const language = [...code.classList].find(name => name.startsWith("language-"));
  tools.querySelector(".code-language").textContent = language?.slice(9) || "Code";
  code.parentElement.before(tools);

  const button = tools.querySelector("button");
  const status = tools.querySelector("[role=status]");
  let reset;
  button.addEventListener("click", async () => {
    clearTimeout(reset);
    try {
      await navigator.clipboard.writeText(code.textContent);
      button.textContent = "Copied";
      status.textContent = "Code copied to clipboard.";
    } catch {
      window.getSelection()?.selectAllChildren(code);
      button.textContent = "Copy manually";
      status.textContent = "Clipboard unavailable. Copy the selected code manually.";
    }
    reset = setTimeout(() => {
      button.textContent = "Copy";
      status.textContent = "";
    }, 2500);
  });
}
