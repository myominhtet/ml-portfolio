// All demos use local examples or historical results. No model or API is required.
const examples = {
  wsdm: {
    label: "WSDM Cup · Training example",
    title: "What happens when the replies swap?",
    caption: "A reader asks “What is half of ten?” and prefers “Five”.",
    options: ["Original order", "Swap replies"],
    render(swap) {
      const pairs = [["Five", 95], ["Seven", 5]];
      if (swap) pairs.reverse();
      return pairs.map(([text, value], i) => bar(`${"AB"[i]} · ${text}`, value, value + "%")).join("") +
        `<p>The 95% training target follows “Five” to slot ${swap ? "B" : "A"}. These values illustrate label smoothing.</p>`;
    }
  },
  rogii: {
    label: "ROGII · Historical results",
    title: "Which adjustment wins?",
    caption: "Compare three runs by root mean squared error (RMSE). Lower is better.",
    options: ["Public scores", "Private scores"],
    render(which) {
      const runs = [["0.5×", 6.242, 7.543], ["1.5×", 6.054, 7.545], ["2.4×", 5.991, 7.659]];
      const metric = which + 1;
      runs.sort((a, b) => a[metric] - b[metric]);
      return runs.map((run, i) =>
        `<div class="run"><span>#${i + 1}</span><b>${run[0]}</b><span>${run[metric].toFixed(3)} RMSE</span></div>`
      ).join("") + (which ?
        "<p>The public winner dropped to third. The 1.5× submission earned the silver medal.</p>" :
        "<p>The 2.4× run leads on the public split. Switch to private scores to see how the ranking changes.</p>");
    }
  },
  "science-exam": {
    label: "LLM Science Exam · Scoring example",
    title: "How much is a correct answer worth?",
    caption: "C is correct. Choose where it ranks among the predictions.",
    options: ["First", "Second", "Third", "Outside top 3"],
    render(i) {
      const answers = ["C A B", "A C B", "A B C", "A B D"][i];
      const score = i === 3 ? 0 : 1 / (i + 1);
      const reason = ["Full credit", "Half credit", "One third of a point", "No credit"][i];
      return bar(answers, score * 100, score.toFixed(3)) +
        `<p>${reason} for this question. The competition averages these scores across all questions.</p>`;
    }
  },
  experience: {
    label: "Document review · Fictional receipts",
    title: "What if a scan misses an amount?",
    caption: "Retry the same packet and see what changes in the draft.",
    options: ["First read", "Retry", "Retry again"],
    render(i) {
      const note = [
        "One amount needs review. The known subtotal is 120.00.",
        "The second amount is now readable. The total is 155.00.",
        "The second receipt appears just once, even after another retry. The total stays at 155.00."
      ];
      return bar("Receipt 01", 100, "120.00") + bar("Receipt 02", i ? 35 / 1.2 : 0, i ? "35.00" : "Check") +
        `<p>${note[i]}</p>`;
    }
  }
};

function bar(label, width, value) {
  return `<div class="bar"><span>${label}</span><div><i style="width:${width}%"></i></div><b>${value}</b></div>`;
}

function showExample(el, example) {
  el.innerHTML = `<div class="demo-label">${example.label}</div>
    <h2 id="demo-title">${example.title}</h2><p>${example.caption}</p>
    <div role="group" aria-labelledby="demo-title">${example.options.map(label =>
      `<button type="button">${label}</button>`).join("")}</div>
    <div class="result" aria-live="polite" aria-atomic="true"></div>`;
  const buttons = el.querySelectorAll("button");
  const result = el.querySelector(".result");
  function select(index) {
    buttons.forEach((button, i) => button.setAttribute("aria-pressed", String(i === index)));
    result.innerHTML = example.render(index);
  }
  buttons.forEach((button, i) => button.addEventListener("click", () => select(i)));
  select(0);
  el.hidden = false;
}

const inline = document.querySelector("#demo");
if (inline) {
  showExample(inline, examples[inline.dataset.example]);
  document.querySelector('a[href="#demo"]').hidden = false;
}

const dialog = document.querySelector("#demo-dialog");
if (dialog && dialog.showModal) {
  for (const button of document.querySelectorAll("[data-demo]")) {
    button.hidden = false;
    button.addEventListener("click", () => {
      const slug = button.dataset.demo;
      showExample(dialog.querySelector("[data-example]"), examples[slug]);
      dialog.querySelector(".full-report").href = slug + ".html";
      dialog.showModal();
      dialog.scrollTop = 0;
    });
  }
  dialog.addEventListener("click", event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
}
