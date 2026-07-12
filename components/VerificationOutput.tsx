type VerificationOutputProps = {
  command?: string;
  output: string;
};

export function VerificationOutput({ command, output }: VerificationOutputProps) {
  return (
    <div className="terminal-panel">
      {command ? <p className="terminal-panel__command">$ {command}</p> : null}
      <pre className="terminal-panel__output">{output.trim()}</pre>
    </div>
  );
}
