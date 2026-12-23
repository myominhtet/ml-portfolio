// The reports are readable without JavaScript. These examples need no network requests.
const examples = {
  wsdm: {
    title: "What happens when the answers swap?",
    caption: "Illustrative training pair · What is half of ten?",
    options: ["Original order", "Swap replies"],
    render(swap) {
      const pairs = [["Five", 95], ["Seven", 5]];
      if (swap) pairs.reverse();
      return pairs.map(([text, value], i) => bar(`${"AB"[i]} · ${text}`, value, value + "%")).join("") +
        "<p>The target moves with the preferred answer. These are smoothed training labels.</p>";
    }
  },
  rogii: {
    title: "Which setting would you choose?",
    caption: "Historical results · Lower error is better",
    options: ["Public scores", "Private scores"],
    render(which) {
      const runs = [["0.5×", 6.242, 7.543], ["1.5×", 6.054, 7.545], ["2.4×", 5.991, 7.659]];
      const scores = runs.map(run => run[which + 1]);
      return runs.map(([name], i) => bar(name, scores[i] * 100 / 8, scores[i].toFixed(3))).join("") +
        (which ? "<p>The 2.4× run finished last among these three. The 1.5× submission earned the medal.</p>" :
          "<p>Increasing the adjustment lowered public RMSE at every step. Compare the private scores.</p>");
    }
  },
  "science-exam": {
    title: "How much is a correct answer worth?",
    caption: "Illustrative question · C is correct. Choose its rank.",
    options: ["First", "Second", "Third", "Outside top 3"],
    render(i) {
      const rows = ["C A B", "A C B", "A B C", "A B D"];
      const score = [1, 0.5, 1 / 3, 0][i];
      return bar(rows[i], score * 100, score.toFixed(3)) +
        "<p>AP@3 for one question. The competition averages these values across all questions.</p>";
    }
  },
  experience: {
    title: "Follow a receipt through review",
    caption: "Illustrative workflow · Two fictional receipts",
    options: ["First read", "Retry", "Retry again"],
    render(i) {
      const note = [
        "One amount needs review. The known subtotal is 120.00.",
        "The second amount is now readable. The total is 155.00.",
        "The same document was processed twice more. Its amount still appears once."
      ];
      return bar("Receipt 01", 100, "120.00") + bar("Receipt 02", i ? 35 / 1.2 : 0, i ? "35.00" : "Check") +
        `<p>${note[i]}</p>`;
    }
  }
};

function bar(label, width, value) {
  return `<div class="bar"><span>${label}</span><div><i style="width:${width}%"></i></div><b>${value}</b></div>`;
}

for (const el of document.querySelectorAll("[data-example]")) {
  const example = examples[el.dataset.example];
  if (!example) continue;
  el.innerHTML = `<strong>${example.title}</strong><p>${example.caption}</p>
    <div role="group" aria-label="${example.title}">${example.options.map(label =>
      `<button type="button">${label}</button>`).join("")}</div><div aria-live="polite" aria-atomic="true"></div>`;
  const buttons = el.querySelectorAll("button");
  const select = index => {
    buttons.forEach((button, i) => button.setAttribute("aria-pressed", String(i === index)));
    el.lastElementChild.innerHTML = example.render(index);
  };
  buttons.forEach((button, i) => button.addEventListener("click", () => select(i)));
  select(0);
  el.hidden = false;
}
