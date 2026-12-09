export const jsonHeaders = { 'Content-Type': 'application/json' };

export async function stream(path, settings, handle, signal) {
  const response = await fetch(path, {
    method: 'POST',
    headers: jsonHeaders,
    body: JSON.stringify(settings),
    signal,
  });
  if (!response.ok || !response.body) {
    throw new Error(`The API could not start the run (HTTP ${response.status}).`);
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  let buffer = '';
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const lines = buffer.split('\n');
      buffer = lines.pop();
      for (const line of lines) if (line) await handle(JSON.parse(line));
    }
    if (buffer.trim()) await handle(JSON.parse(buffer));
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

export function download(data, filename, mimeType) {
  const url = URL.createObjectURL(new Blob([data], { type: mimeType }));
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export const percent = new Intl.NumberFormat('en', { style: 'percent', maximumFractionDigits: 2 });
