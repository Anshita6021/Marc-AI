document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-confirm]").forEach((form) => {
    form.addEventListener("submit", (event) => {
      if (!window.confirm(form.dataset.confirm)) event.preventDefault();
    });
  });

  document.querySelectorAll("[data-copy-target]").forEach((button) => {
    button.addEventListener("click", async () => {
      const target = document.getElementById(button.dataset.copyTarget);
      if (!target) return;
      try {
        await navigator.clipboard.writeText(target.value || target.textContent || "");
        const previous = button.textContent;
        button.textContent = "Copied";
        window.setTimeout(() => { button.textContent = previous; }, 1400);
      } catch {
        target.focus();
        target.select();
        document.execCommand("copy");
      }
    });
  });

  document.querySelectorAll("[data-edit-content]").forEach((form) => {
    form.addEventListener("submit", () => {
      const textarea = document.getElementById(form.dataset.editContent);
      const hidden = form.querySelector('input[name="output_text"]');
      if (textarea && hidden) hidden.value = textarea.value;
    });
  });
});

window.markaiCharts = (data) => {
  if (!window.Chart) return;
  const colors = ["#817395", "#83a18b", "#d6a17f", "#8497b2", "#cfb777", "#a58aa7"];
  const makeChart = (id, type, labels, values, label) => {
    const canvas = document.getElementById(id);
    if (!canvas) return;
    const numericValues = values.map((value) => Number(value) || 0);
    if (!labels.length || !numericValues.some((value) => value > 0)) {
      canvas.hidden = true;
      const empty = document.createElement("p");
      empty.className = "chart-empty";
      empty.textContent = "No data to show yet.";
      canvas.parentElement.append(empty);
      return;
    }
    new Chart(canvas, {
      type,
      data: {
        labels,
        datasets: [{
          label,
          data: numericValues,
          backgroundColor: type === "line" ? "rgba(120,107,145,.13)" : colors,
          borderColor: type === "line" ? "#786b91" : "#fffefa",
          borderWidth: type === "line" ? 2 : 2,
          fill: type === "line",
          tension: .25,
          borderRadius: type === "bar" ? 5 : 0,
          pointRadius: type === "line" ? 3 : 0,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 450 },
        plugins: {
          legend: {
            display: type === "doughnut",
            position: "bottom",
            labels: { boxWidth: 9, usePointStyle: true, font: { size: 10 }, padding: 14 },
          },
          tooltip: { callbacks: { label: (context) => `${context.label}: ${context.formattedValue}` } },
        },
        scales: type === "doughnut" ? {} : {
          y: { beginAtZero: true, grid: { color: "#f1eee8" }, ticks: { precision: 0, font: { size: 9 } } },
          x: {
            grid: { display: false },
            ticks: { autoSkip: true, maxRotation: 25, minRotation: 0, font: { size: 9 } },
          },
        },
      },
    });
  };
  makeChart("status-chart", "doughnut", data.status.map((item) => item.status), data.status.map((item) => item.total), "Campaigns");
  makeChart("channel-chart", "bar", data.channels.map((item) => item.channel), data.channels.map((item) => item.total), "Campaigns");
  makeChart("content-chart", "line", data.content.map((item) => item.period), data.content.map((item) => item.total), "Drafts");
};
