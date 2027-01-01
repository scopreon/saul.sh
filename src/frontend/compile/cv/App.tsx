export function App() {
  return (
    <>
      {/* Phones often can't show a PDF inside a page. */}
      <p>
        <a href="/api/cv">Open as PDF</a>
      </p>
      <iframe
        src="/api/cv"
        style={{ flex: 1, width: '100%', border: 'none' }}
        title="CV"
      />
    </>
  );
}
