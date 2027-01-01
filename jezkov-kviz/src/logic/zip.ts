/** Zip brez stiskanja (PNG je že stisnjen): dovolj za prenos vseh risb v eni datoteki. */
const TABLE = (() => { const t = new Uint32Array(256); for (let i = 0; i < 256; i++) { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[i] = c >>> 0; } return t; })();
const crc32 = (d: Uint8Array) => { let c = 0xffffffff; for (let i = 0; i < d.length; i++) c = TABLE[(c ^ d[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };

export async function makeZip(files: { name: string; blob: Blob; ts: number }[]): Promise<Blob> {
  const parts: BlobPart[] = [], dir: BlobPart[] = [];
  let at = 0, dirSize = 0;
  for (const f of files) {
    const name = new TextEncoder().encode(f.name), crc = crc32(new Uint8Array(await f.blob.arrayBuffer())), t = new Date(f.ts);
    const time = (t.getHours() << 11) | (t.getMinutes() << 5) | (t.getSeconds() >> 1), date = ((t.getFullYear() - 1980) << 9) | ((t.getMonth() + 1) << 5) | t.getDate();
    const common = (v: DataView, o: number) => { v.setUint16(o, 20, true); v.setUint16(o + 6, time, true); v.setUint16(o + 8, date, true); v.setUint32(o + 10, crc, true); v.setUint32(o + 14, f.blob.size, true); v.setUint32(o + 18, f.blob.size, true); v.setUint16(o + 22, name.length, true); };
    const a = new DataView(new ArrayBuffer(30)); a.setUint32(0, 0x04034b50, true); common(a, 4);
    const b = new DataView(new ArrayBuffer(46)); b.setUint32(0, 0x02014b50, true); b.setUint16(4, 20, true); common(b, 6); b.setUint32(42, at, true);
    parts.push(a.buffer, name, f.blob); dir.push(b.buffer, name);
    at += 30 + name.length + f.blob.size; dirSize += 46 + name.length;
  }
  const e = new DataView(new ArrayBuffer(22)); e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true); e.setUint32(12, dirSize, true); e.setUint32(16, at, true);
  return new Blob([...parts, ...dir, e.buffer], { type: 'application/zip' });
}
