"use client";

// Figma image lightbox: a clearly labelled sample, never a captured photo.
export function SampleAttachment({ onClose }: { onClose: () => void }) {
  return (
    <div
      className="lightbox"
      role="dialog"
      aria-modal="true"
      aria-label="Medicine package"
      lang="en"
    >
      <div className="bedside-bar">
        <h2>Medicine package</h2>
        <button type="button" className="bedside-close" onClick={onClose}>
          Close ×
        </button>
      </div>
      <div className="lightbox-frame">
        <p className="summary-tags">
          <span>ILLUSTRATIVE SAMPLE</span>
        </p>
        <div className="lightbox-pack">
          <b>MEDICINE PACK</b>
          <small>Warfarin • demo label</small>
          <div className="lightbox-bars" aria-hidden="true" />
        </div>
      </div>
      <p>This is a sample attachment, not a captured photo.</p>
    </div>
  );
}
