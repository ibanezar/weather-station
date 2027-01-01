import { useEffect, useState, useSyncExternalStore } from 'react';
import { clearDrawings, countDrawings, listDrawings, onGallery } from '../logic/gallery';
import { cloudState, onCloud, restoreTrash, syncNow } from '../logic/cloud';
import { makeZip } from '../logic/zip';

const slug = (s: string) => s.toLowerCase().replace(/[čšž]/g, (c) => ({ č: 'c', š: 's', ž: 'z' })[c]!).replace(/[^a-z0-9]+/g, '-');
/** Število risb z ujemanjem: 1 RISBA, 2 RISBI, 3 RISBE, 5 RISB. */
export const nRisb = (n: number) => `${n} ${n % 100 === 1 ? 'RISBA' : n % 100 === 2 ? 'RISBI' : n % 100 === 3 || n % 100 === 4 ? 'RISBE' : 'RISB'}`;

/** Risbe v starševskem delu: stanje oblaka, prenos v datoteko, vrnitev izbrisanih, izbris vseh. */
export function ArtParent() {
  const cloud = useSyncExternalStore(onCloud, cloudState);
  const [n, setN] = useState<number | null>(null);
  const [confirm, setConfirm] = useState(false);
  const [zip, setZip] = useState<{ file: File; n: number } | 'busy' | null>(null);
  const [msg, setMsg] = useState('');
  useEffect(() => { const f = () => { countDrawings().then(setN).catch(() => setN(0)); setZip((z) => (z === 'busy' ? z : null)); }; f(); return onGallery(f); }, []);

  const prepare = async () => {
    setZip('busy'); setMsg('');
    try {
      const list = (await listDrawings()).reverse();
      const files = list.map((d, i) => ({ name: `risbe/${new Date(d.ts).toLocaleDateString('sv-SE')}-${String(i + 1).padStart(3, '0')}-${slug(d.idea)}.png`, blob: d.blob, ts: d.ts }));
      setZip({ file: new File([await makeZip(files)], `risbe-${new Date().toLocaleDateString('sv-SE')}.zip`, { type: 'application/zip' }), n: list.length });
    } catch { setZip(null); setMsg('PRIPRAVA NI USPELA. POSKUSI ZNOVA.'); }
  };
  // drugi dotik: iPad dovoli meni za shranjevanje samo neposredno po dotiku, zato je datoteka pripravljena vnaprej
  const store = async (file: File) => {
    if (/iPad|iPhone|Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1 && navigator.canShare?.({ files: [file] })) {
      try { await navigator.share({ files: [file] }); } catch { /* preklicano */ }
      return;
    }
    const a = document.createElement('a'), url = URL.createObjectURL(file);
    a.href = url; a.download = file.name; a.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 60000);
  };
  const line = !cloud.on ? 'SKUPNA GALERIJA NA TEJ NAPRAVI NI VKLOPLJENA. RISBE SO SAMO TUKAJ.'
    : cloud.busy ? `USKLAJUJEM: ${cloud.done} OD ${cloud.total}`
    : cloud.error === 'net' ? 'OBLAK TRENUTNO NI DOSEGLJIV. RISBE SO VARNE NA TEJ NAPRAVI IN SE POŠLJEJO POZNEJE.'
    : cloud.error === 'full' ? 'OBLAK JE POLN. NOVE RISBE SO SAMO NA TEJ NAPRAVI.'
    : cloud.error === 'key' ? 'OBLAK NE PREPOZNA GESLA. RISBE SO SAMO NA TEJ NAPRAVI.'
    : 'VSE RISBE SO V SKUPNI GALERIJI IN NA VSEH VAŠIH NAPRAVAH.';
  return (
    <section className="psec art-parent">
      <h2>RISBE</h2>
      <p className={`pnote strong cloud-line ${cloud.error ? 'bad' : ''}`} role="status">{line}</p>
      <div className="confirm-row">
        {cloud.on && <button className="plain cloud-sync" disabled={cloud.busy} onClick={() => { void syncNow(); }}>USKLADI ZDAJ</button>}
        {zip && zip !== 'busy'
          ? <button className="plain zip-save" onClick={() => { void store(zip.file); }}>SHRANI DATOTEKO ({nRisb(zip.n)})</button>
          : <button className="plain zip-make" disabled={!n || zip === 'busy'} onClick={prepare}>{zip === 'busy' ? 'PRIPRAVLJAM ...' : 'PRENESI VSE RISBE'}</button>}
        {cloud.on && cloud.trash > 0 && (
          <button className="plain cloud-restore" disabled={cloud.busy} onClick={async () => { const k = await restoreTrash(); setMsg(k < 0 ? 'VRNITEV NI USPELA. POSKUSI ZNOVA.' : `VRNJENO: ${nRisb(k)}`); }}>VRNI IZBRISANE ({cloud.trash})</button>
        )}
      </div>
      {msg && <p className="pnote strong" role="status">{msg}</p>}
      {!confirm
        ? <button className="danger" onClick={() => setConfirm(true)} disabled={!n}>IZBRIŠI VSE RISBE</button>
        : (
          <div className="confirm">
            <div className="pnote strong">ALI RES ŽELIŠ IZBRISATI VSE RISBE{cloud.on ? ' NA VSEH NAPRAVAH' : ''}?</div>
            <div className="confirm-row">
              <button className="danger" onClick={async () => { await clearDrawings(); setConfirm(false); }}>DA, IZBRIŠI</button>
              <button className="plain" onClick={() => setConfirm(false)}>NE</button>
            </div>
          </div>
        )}
      <p className="pnote">V OBLAKU SO RISBE ŠIFRIRANE IN JIH BREZ GESLA NE MORE PREBRATI NIHČE. IZBRISANE LAHKO VRNEŠ ŠE 30 DNI. UKAZ »IZBRIŠI NAPREDEK« RISB NE IZBRIŠE.</p>
    </section>
  );
}
