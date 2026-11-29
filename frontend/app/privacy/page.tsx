export const metadata = { title: "Privacy" };

export default function Privacy() {
  return (
    <div className="mx-auto max-w-3xl px-4 pt-14">
      <h1 className="font-display text-4xl font-semibold">Your privacy</h1>
      <p className="mt-3 text-sm opacity-70">Summary for the development build. The full privacy notice will be published before launch.</p>
      <ul className="mt-8 space-y-4 text-lg">
        <li>Live guidance runs <strong>on your device</strong>. Video is uploaded only when you press Submit.</li>
        <li>Raw video is <strong>deleted automatically</strong> after processing (currently within 72 hours).</li>
        <li>Your scan is shared only with the tailor you choose. You can <strong>delete it at any time</strong>.</li>
        <li>Scans are <strong>never used to train models</strong> unless you separately opt in.</li>
        <li>No facial recognition, identity inference or body scoring. Ever.</li>
        <li>FITOVA is for adults (18+).</li>
      </ul>
      <p className="mt-8">Questions: <a className="accent underline" href="mailto:privacy@fitovaai.com">privacy@fitovaai.com</a></p>
    </div>
  );
}
