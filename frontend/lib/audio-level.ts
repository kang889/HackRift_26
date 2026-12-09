// Meter a live signal locally. Only a normalized level leaves this function.
export function observeAudioLevel(
  context: AudioContext,
  source: AudioNode,
  update: (level: number) => void,
) {
  const analyser = context.createAnalyser();
  analyser.fftSize = 512;
  source.connect(analyser);
  const samples = new Float32Array(analyser.fftSize);
  let animation = 0;
  let smoothed = 0;
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  function frame() {
    analyser.getFloatTimeDomainData(samples);
    let energy = 0;
    for (const sample of samples) energy += sample * sample;
    const level = Math.min(1, Math.sqrt(energy / samples.length) * 5);
    smoothed += (level - smoothed) * (level > smoothed ? 0.45 : 0.16);
    update(reduceMotion.matches ? 0 : smoothed);
    animation = requestAnimationFrame(frame);
  }

  animation = requestAnimationFrame(frame);
  return () => {
    cancelAnimationFrame(animation);
    source.disconnect(analyser);
    analyser.disconnect();
    update(0);
  };
}
