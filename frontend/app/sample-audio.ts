// Self-contained, quiet 2-second test tone. Not speech or a reviewed prompt.
export function sampleAudio(fallback = false): Blob {
  const rate = 16000;
  const count = rate * 2;
  const buffer = new ArrayBuffer(44 + count * 2);
  const view = new DataView(buffer);
  function text(offset: number, value: string) {
    for (let i = 0; i < value.length; i++)
      view.setUint8(offset + i, value.charCodeAt(i));
  }
  text(0, "RIFF");
  view.setUint32(4, 36 + count * 2, true);
  text(8, "WAVE");
  text(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, rate, true);
  view.setUint32(28, rate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  text(36, "data");
  view.setUint32(40, count * 2, true);
  for (let i = 0; i < count; i++) {
    const fade = Math.min(1, i / 800, (count - i) / 800);
    view.setInt16(
      44 + i * 2,
      Math.sin((i * 2 * Math.PI * (fallback ? 330 : 440)) / rate) * 2400 * fade,
      true,
    );
  }
  return new Blob([buffer], { type: "audio/wav" });
}
