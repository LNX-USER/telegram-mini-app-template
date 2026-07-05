const wrapperStyle: React.CSSProperties = {
  position: 'fixed',
  inset: 0,
  display: 'flex',
  alignItems: 'center',
  justifyContent: 'center',
  background: '#0b0b0b',
  zIndex: 1,
};

const spinnerStyle: React.CSSProperties = {
  width: 32,
  height: 32,
  borderRadius: '50%',
  border: '2px solid rgba(255, 255, 255, 0.12)',
  borderTopColor: 'rgba(255, 255, 255, 0.75)',
  animation: 'routeFallbackSpin 0.8s linear infinite',
};

const RouteFallback = () => (
  <div style={wrapperStyle} aria-busy="true" aria-live="polite">
    <style>
      {`@keyframes routeFallbackSpin { to { transform: rotate(360deg); } }`}
    </style>
    <div style={spinnerStyle} />
  </div>
);

export default RouteFallback;
