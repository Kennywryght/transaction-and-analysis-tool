import { api, ApiError } from "./api";

interface Upload { id: string; ready: boolean; part_size: number; received: number[];
  duplicate?: boolean }

async function retry<T>(action: () => Promise<T>): Promise<T> {
  for (let attempt = 0; ; attempt++) {
    try {
      return await action();
    } catch (error) {
      const permanent = error instanceof ApiError && error.status < 500;
      if (permanent || attempt === 5) throw error;
      await new Promise((done) => setTimeout(done, 1000 * 2 ** attempt));
    }
  }
}

/** Resumable upload (FR-026): choosing the same file again sends only missing parts. */
export async function upload(projectId: string, file: File, details: object,
  progress: (percent: number) => void): Promise<boolean> {
  const key = `upload:${projectId}:${file.name}:${file.size}:${file.lastModified}`;
  const saved = localStorage.getItem(key);
  let state = saved ? await api<Upload>(`/uploads/${saved}`).catch(() => null) : null;
  state ??= await api<Upload>(`/projects/${projectId}/uploads`, { ...details, size: file.size });
  localStorage.setItem(key, state.id);
  const { id, part_size: size, received } = state;
  const total = Math.ceil(file.size / size);
  for (let n = 0; !state.ready && n < total; n++) {
    if (!received.includes(n)) {
      await retry(() => api(`/uploads/${id}/parts/${n}`,
        file.slice(n * size, (n + 1) * size), "PUT"));
    }
    progress(Math.round(((n + 1) / total) * 100));
  }
  const done = await retry(() => api<Upload>(`/uploads/${id}/complete`, undefined, "POST"));
  localStorage.removeItem(key);
  return done.duplicate ?? false;
}
