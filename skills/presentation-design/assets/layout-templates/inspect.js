(() => {
  const prefs = globalThis.presentationQA;
  const slides = [...document.querySelectorAll(".slide")];
  const selected = new URLSearchParams(location.search).get("slide");
  if (selected) {
    document.body.classList.add("preview");
    for (const slide of slides) slide.hidden = slide.dataset.slideId !== selected;
    return;
  }

  const navigation = document.querySelector(".deck-nav");
  const go = (offset) => {
    const current = slides.reduce((best, slide, index) =>
      Math.abs(slide.getBoundingClientRect().top) < Math.abs(slides[best].getBoundingClientRect().top) ? index : best, 0);
    slides[Math.max(0, Math.min(slides.length - 1, current + offset))].scrollIntoView();
  };
  navigation.addEventListener("click", (event) => {
    const step = Number(event.target.dataset.step);
    if (step) go(step);
  });
  document.addEventListener("keydown", (event) => {
    const offsets = { ArrowLeft: -1, PageUp: -1, ArrowRight: 1, PageDown: 1 };
    if (!(event.key in offsets) || event.altKey || event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    go(offsets[event.key]);
  });
  if (new URLSearchParams(location.search).get("qa") !== "1") return;

  const geometry = (node) => {
    const box = node.getBoundingClientRect();
    return { x: box.x, y: box.y, width: box.width, height: box.height };
  };
  const channels = (color) => color.match(/[\d.]+/g)?.map(Number);
  const luminance = (rgb) => rgb.slice(0, 3).map((v) => {
    const n = v / 255;
    return n <= .04045 ? n / 12.92 : ((n + .055) / 1.055) ** 2.4;
  }).reduce((sum, value, index) => sum + value * [.2126, .7152, .0722][index], 0);
  const contrast = (node, text) => {
    if (!text || (text.length === 4 && text[3] !== 1)) return null;
    for (let layer = node; layer; layer = layer.parentElement) {
      const style = getComputedStyle(layer);
      if (style.backgroundImage !== "none" || Number(style.opacity) !== 1) return null;
      const fill = channels(style.backgroundColor);
      if (!fill || fill[3] === 0) continue;
      if (fill.length === 4 && fill[3] !== 1) return null;
      const values = [luminance(fill), luminance(text)].sort((a, b) => b - a);
      return (values[0] + .05) / (values[1] + .05);
    }
    return null;
  };
  const measure = (slide) => {
    const findings = [];
    const bounds = slide.getBoundingClientRect();
    const tracked = [...slide.querySelectorAll("[data-qa-text], [data-qa-box]")];
    const tolerance = prefs.layout_tolerance_px;
    const add = (severity, code, message) => findings.push({ severity, code, message });
    if (Math.abs(bounds.width - prefs.canvas[0]) > tolerance ||
        Math.abs(bounds.height - prefs.canvas[1]) > tolerance) {
      add("error", "aspect_ratio", "Slide canvas differs from the declared dimensions.");
    }
    if (slide.scrollWidth > slide.clientWidth + tolerance || slide.scrollHeight > slide.clientHeight + tolerance) {
      add("error", "overflow", "Slide content extends beyond the scroll box.");
    }
    for (const node of tracked) {
      const box = node.getBoundingClientRect();
      const style = getComputedStyle(node);
      const label = node.textContent.trim().slice(0, 50) || node.getAttribute("alt") || node.tagName;
      if (!node.getClientRects().length) {
        add("error", "hidden_content", label);
        continue;
      }
      if (box.left < bounds.left - tolerance || box.top < bounds.top - tolerance ||
          box.right > bounds.right + tolerance || box.bottom > bounds.bottom + tolerance) {
        add("error", "outside_slide", label);
      }
      if (node.hasAttribute("data-qa-text")) {
        const range = document.createRange();
        range.selectNodeContents(node);
        const textBox = range.getBoundingClientRect();
        const clipsText = ["hidden", "clip", "scroll", "auto"].includes(style.overflowY);
        if (textBox.right > box.right + tolerance || textBox.left < box.left - tolerance ||
            textBox.bottom > bounds.bottom + tolerance ||
            (clipsText && node.clientHeight && node.scrollHeight > node.clientHeight + tolerance)) {
          add("error", "text_overflow", label);
        }
        const size = parseFloat(style.fontSize);
        if (size < prefs.min_font_px && !node.closest("footer")) add("warning", "tiny_text", label);
        const ratio = contrast(node, channels(style.color));
        const large = size >= prefs.large_text_px ||
          (size >= prefs.large_bold_text_px && Number(style.fontWeight) >= prefs.large_bold_weight);
        const minimum = large ? prefs.contrast_large_text : prefs.contrast_small_text;
        if (ratio !== null && ratio < minimum) add("warning", "contrast", label + " (" + ratio.toFixed(2) + ":1)");
      }
    }
    for (const group of slide.querySelectorAll("[data-qa-group]")) {
      const peers = [...group.children].filter((node) => node.hasAttribute("data-qa-box"));
      for (let i = 0; i < peers.length; i++) {
        const a = peers[i].getBoundingClientRect();
        for (const other of peers.slice(i + 1)) {
          const b = other.getBoundingClientRect();
          if (Math.min(a.right, b.right) - Math.max(a.left, b.left) >= prefs.min_overlap_px &&
              Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) >= prefs.min_overlap_px) {
            add("error", "overlap", peers[i].tagName + " overlaps " + other.tagName + " in " + group.className);
          }
        }
      }
    }
    for (const img of slide.querySelectorAll("img")) {
      if (!img.complete || !img.naturalWidth) add("error", "broken_image", img.alt);
    }
    return {
      id: slide.dataset.slideId, width: bounds.width, height: bounds.height, findings,
      visible_characters: slide.innerText.replace(/\s/g, "").length,
      elements: tracked.map((node) => ({
        tag: node.tagName, text: node.textContent.trim().slice(0, 80), ...geometry(node)
      }))
    };
  };
  const collect = async () => {
    if (document.readyState !== "complete") {
      await new Promise((resolve) => window.addEventListener("load", resolve, { once: true }));
    }
    await document.fonts.ready;
    const ctx = document.createElement("canvas").getContext("2d");
    const sample = "한글 조판 가독성 Typography 95 ms";
    const measureFont = (family) => {
      ctx.font = "32px " + family;
      return ctx.measureText(sample).width;
    };
    const font_families = Object.fromEntries(prefs.fonts.map((font) => [
      font, ["serif", "monospace", "sans-serif"].some((fallback) =>
        Math.abs(measureFont(JSON.stringify(font) + "," + fallback) - measureFont(fallback)) > .1)
    ]));
    if (!Object.values(font_families).some(Boolean) && document.documentElement.lang.startsWith("ko")) {
      document.documentElement.dataset.qaFont = "fallback";
    }
    const payload = { slides: slides.map(measure), font_families };
    if (document.documentElement.dataset.qaFont) {
      payload.slides[0].findings.push({
        severity: "warning", code: "font_fallback", message: "No preferred Korean family was detected; inspect glyphs."
      });
    }
    const output = document.createElement("script");
    output.type = "application/json";
    output.id = "presentation-geometry";
    output.textContent = JSON.stringify(payload).replace(/</g, "\\u003c");
    document.body.append(output);
  };
  collect();
})();
