export function ComputeIllustration() {
  return (
    <div
      className="compute-visual"
      aria-label="Diagram of a dedicated GPU node connecting a model, API, and monitoring"
      role="img"
    >
      <div className="visual-grid" />
      <span className="visual-label label-top">PRIVATE GPU NODE / 01</span>
      <span className="visual-label label-left">01 / MODEL</span>
      <span className="visual-label label-right">03 / API</span>
      <span className="visual-label label-bottom">02 / OBSERVABILITY</span>
      <div className="orbit orbit-one" />
      <div className="orbit orbit-two" />
      <div className="node-shadow" />
      <div className="gpu-cube">
        <div className="cube-top" />
        <div className="cube-side" />
        <div className="cube-front">
          <div className="cube-icon">
            <i />
            <i />
            <i />
            <i />
          </div>
          <span>RC</span>
        </div>
      </div>
      <div className="visual-chip chip-model">
        <span className="chip-symbol">✳</span>
        <div>
          <strong>OPEN MODELS</strong>
          <small>Deployed for you</small>
        </div>
      </div>
      <div className="visual-chip chip-api">
        <span className="chip-symbol">↗</span>
        <div>
          <strong>YOUR API</strong>
          <small>Private endpoint</small>
        </div>
      </div>
      <div className="visual-chip chip-monitor">
        <span className="chip-symbol">▥</span>
        <div>
          <strong>MONITORING</strong>
          <small>Managed operations</small>
        </div>
      </div>
    </div>
  );
}
