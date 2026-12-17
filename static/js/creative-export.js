document.addEventListener("DOMContentLoaded", () => {
  const root = document.querySelector("[data-creative-export]");
  if (!root) return;

  const source = document.getElementById("generated-output");
  const canvas = root.querySelector(".creative-canvas");
  const context = canvas?.getContext("2d");
  const count = root.querySelector("[data-slide-count]");
  const imageInput = root.querySelector("[data-creative-image]");
  const aspectRatio = root.querySelector("[data-aspect-ratio]");
  const customSize = root.querySelector("[data-custom-size]");
  const customWidth = root.querySelector("[data-custom-width]");
  const customHeight = root.querySelector("[data-custom-height]");
  if (!source || !canvas || !context || !count) return;

  let slides = [];
  let currentSlide = 0;
  let productImage = null;
  const savedPalette = (root.dataset.palette || "").match(/#[\da-f]{6}\b/gi);
  const palette = savedPalette?.length
    ? savedPalette.slice(0, 5)
    : ["#e2f3f5", "#e4f2f8", "#e8f4ef", "#d7ebef", "#f3fafb"];
  const brand = root.dataset.brand || "Your brand";
  const sizes = {
    "1:1": [1080, 1080],
    "4:5": [1080, 1350],
    "9:16": [1080, 1920],
    "16:9": [1920, 1080],
  };

  const cleanCopy = (text) => text
    .split("\n")
    .filter((line) => !/^(keywords|hashtags|sound direction|demo draft)\b/i.test(line.trim()))
    .join("\n")
    .trim();

  const getSlides = (text) => {
    const slideParts = cleanCopy(text).split(/(?=(?:Slide|Frame|Page)\s+\d+\s*:)/i).map((part) => part.trim()).filter(Boolean);
    if (slideParts.length > 1 || /^(?:Slide|Frame|Page)\s+1\s*:/i.test(slideParts[0] || "")) {
      return slideParts.map((part) => part.replace(/^(?:Slide|Frame|Page)\s+\d+\s*:\s*/i, "").trim());
    }
    return [cleanCopy(text)];
  };

  const drawWrapped = (text, x, y, maxWidth, lineHeight, maxLines) => {
    const words = text.split(/\s+/);
    let line = "";
    let lines = 0;
    for (const word of words) {
      const candidate = line ? `${line} ${word}` : word;
      if (context.measureText(candidate).width > maxWidth && line) {
        context.fillText(line, x, y);
        y += lineHeight;
        lines += 1;
        line = word;
        if (lines >= maxLines) return y;
      } else {
        line = candidate;
      }
    }
    if (line && lines < maxLines) {
      context.fillText(line, x, y);
      y += lineHeight;
    }
    return y;
  };

  const render = () => {
    const width = canvas.width;
    const height = canvas.height;
    const unit = Math.min(width, height);
    const margin = Math.round(unit * .076);
    const headlineSize = Math.round(Math.min(width * .058, height * .046));
    const paragraphSize = Math.round(Math.min(width * .032, height * .027));
    const background = palette[currentSlide % palette.length];
    context.clearRect(0, 0, width, height);
    context.fillStyle = background;
    context.fillRect(0, 0, width, height);

    context.save();
    context.globalAlpha = .18;
    context.fillStyle = "#877997";
    context.beginPath();
    context.arc(width - margin, unit * .085, unit * .23, 0, Math.PI * 2);
    context.fill();
    context.fillStyle = "#d28e69";
    context.beginPath();
    context.arc(unit * .05, height - unit * .08, unit * .2, 0, Math.PI * 2);
    context.fill();
    context.restore();

    if (productImage) {
      const scale = Math.max(width / productImage.width, height / productImage.height);
      const imageWidth = productImage.width * scale;
      const imageHeight = productImage.height * scale;
      context.save();
      context.globalAlpha = .2;
      context.drawImage(productImage, (width - imageWidth) / 2, (height - imageHeight) / 2, imageWidth, imageHeight);
      context.restore();
    }

    const slideText = slides[currentSlide] || "";
    const paragraphs = slideText.split(/\n+/).map((line) => line.trim()).filter(Boolean);
    const headline = (paragraphs.shift() || "A little something for your audience").replace(/^(overlay headline|headline|caption)\s*:\s*/i, "");
    context.fillStyle = "#6f6281";
    context.font = `700 ${Math.round(Math.min(width * .025, height * .02))}px Arial, sans-serif`;
    context.fillText(brand.toUpperCase().slice(0, 36), margin, Math.round(height * .078));
    context.fillStyle = "#3e3940";
    context.font = `700 ${headlineSize}px Arial, sans-serif`;
    let y = drawWrapped(headline, margin, Math.round(height * .233), width - margin * 2, Math.round(headlineSize * 1.23), 5);
    context.fillStyle = "#655f5d";
    context.font = `400 ${paragraphSize}px Arial, sans-serif`;
    y = Math.max(y + Math.round(paragraphSize * 1.3), Math.round(height * .444));
    paragraphs.slice(0, 2).forEach((paragraph) => {
      y = drawWrapped(paragraph, margin, y, width - margin * 2, Math.round(paragraphSize * 1.42), 5) + Math.round(paragraphSize * .9);
    });
    context.fillStyle = "#655a6f";
    context.font = `600 ${Math.round(Math.min(width * .023, height * .019))}px Arial, sans-serif`;
    context.fillText(`${currentSlide + 1} / ${slides.length}`, margin, Math.round(height * .925));
    context.textAlign = "right";
    context.fillText("Made with Marc AI", width - margin, Math.round(height * .925));
    context.textAlign = "left";
    count.textContent = `Slide ${currentSlide + 1} of ${slides.length}`;
  };

  const downloadCanvas = (filename) => {
    canvas.toBlob((blob) => {
      if (!blob) {
        window.alert("This browser could not create the JPG. Try another browser or save the PDF instead.");
        return;
      }
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = filename;
      link.click();
      URL.revokeObjectURL(link.href);
    }, "image/jpeg", .92);
  };

  const escapeHtml = (text) => text.replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[character]);

  const savePdf = () => {
    const printWindow = window.open("", "_blank");
    if (!printWindow) {
      window.alert("Allow pop-ups to print this carousel as a PDF.");
      return;
    }
    const pages = slides.map((slide, index) => {
      currentSlide = index;
      render();
      return `<div class="page"><img alt="Marc AI carousel slide ${index + 1}" src="${canvas.toDataURL("image/jpeg", .92)}"></div>`;
    }).join("");
    currentSlide = 0;
    render();
    printWindow.document.write(`<!doctype html><html><head><title>${escapeHtml(brand)} social carousel</title><style>
      @page{size:${canvas.width}px ${canvas.height}px;margin:0}*{box-sizing:border-box}html,body{margin:0;padding:0}
      .page{width:${canvas.width}px;height:${canvas.height}px;page-break-after:always;break-after:page}
      .page:last-child{page-break-after:auto;break-after:auto}.page img{width:100%;height:100%;object-fit:cover}
      @media print{body{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
    </style></head><body>${pages}<script>window.onload=()=>window.print();</script></body></html>`);
    printWindow.document.close();
  };

  source.addEventListener("input", () => {
    slides = getSlides(source.value);
    currentSlide = 0;
    render();
  });
  root.querySelector("[data-slide-previous]")?.addEventListener("click", () => {
    currentSlide = (currentSlide + slides.length - 1) % slides.length;
    render();
  });
  root.querySelector("[data-slide-next]")?.addEventListener("click", () => {
    currentSlide = (currentSlide + 1) % slides.length;
    render();
  });
  const updateCanvasSize = () => {
    let size = sizes[aspectRatio?.value];
    if (aspectRatio?.value === "custom") {
      if (!customWidth?.reportValidity() || !customHeight?.reportValidity()) return;
      size = [Number(customWidth.value), Number(customHeight.value)];
    }
    if (!size) return;
    [canvas.width, canvas.height] = size;
    render();
  };
  aspectRatio?.addEventListener("change", () => {
    if (customSize) customSize.hidden = aspectRatio.value !== "custom";
    updateCanvasSize();
  });
  customWidth?.addEventListener("change", updateCanvasSize);
  customHeight?.addEventListener("change", updateCanvasSize);
  root.querySelector("[data-download-jpg]")?.addEventListener("click", () => {
    downloadCanvas(`marc-ai-slide-${currentSlide + 1}.jpg`);
  });
  root.querySelector("[data-print-pdf]")?.addEventListener("click", savePdf);
  imageInput?.addEventListener("change", () => {
    const file = imageInput.files?.[0];
    if (!file) {
      productImage = null;
      render();
      return;
    }
    if (!["image/jpeg", "image/png", "image/webp"].includes(file.type) || file.size > 8 * 1024 * 1024) {
      imageInput.value = "";
      window.alert("Choose a JPG, PNG, or WebP product photo up to 8 MB.");
      return;
    }
    const reader = new FileReader();
    reader.addEventListener("load", () => {
      const image = new Image();
      image.addEventListener("load", () => {
        productImage = image;
        render();
      });
      image.src = reader.result;
    });
    reader.readAsDataURL(file);
  });

  slides = getSlides(source.value);
  if (aspectRatio) aspectRatio.value = "4:5";
  render();
});
