class Graphic extends HTMLElement {
  async load(params) {
    if (params.renderType !== "realtime" && params.renderType !== "nonrealtime") {
      throw new Error("Unsupported render type");
    }

    const iframe = document.createElement("iframe");
    iframe.style.width = "100%";
    iframe.style.height = "100%";
    iframe.style.border = "none";
    iframe.src = import.meta.resolve("./resources/static_image.html");

    iframe.onload = () => {
      const doc = iframe.contentWindow.document;

      const imagePath = "images/" + params.data.imageFile;

      const img = doc.getElementById("mainImage");
      const bg = doc.getElementById("bg");

      img.src = imagePath;
      img.alt = params.data.altText;

      bg.style.backgroundImage = `url('${imagePath}')`;
    };

    this.appendChild(iframe);
    this.iframe = iframe;

    return { statusCode: 200 };
  }

  async dispose() {
    this.innerHTML = "";
  }

  async playAction() {
    // Static graphic – nothing to animate
  }

  async stopAction() {
    // Static graphic – nothing to stop
  }
}

export default Graphic;
