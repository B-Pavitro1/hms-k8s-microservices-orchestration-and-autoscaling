(() => {
  const metrics = document.querySelectorAll("[data-count]");
  metrics.forEach((el) => {
    const target = Number(el.getAttribute("data-count") || "0");
    if (!Number.isFinite(target)) return;
    const start = performance.now();
    const duration = 700;
    const tick = (now) => {
      const p = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3);
      el.textContent = String(Math.round(target * eased));
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });

  document.querySelectorAll(".env-card, .doc-card, .stat-grid article").forEach((card, idx) => {
    card.style.animationDelay = `${idx * 30}ms`;
  });
})();
