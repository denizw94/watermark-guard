import type { Register } from 'claude-code'

// Characters worth a closer look; the plugin's wmguard.py decides what is really stripped
// (it keeps emoji joiners, variation selectors in context, and script-specific joiners).
const SUSPECT = /oaicite|oai_citation|contentReference|utm_source=(?:chatgpt|openai|copilot|perplexity|gemini)|turn\d+(?:search|image|news|file|view)\d+|[\u00AD\u180E\u200B-\u200F\u202A-\u202E\u2060-\u206F\uFEFF\uFFF9-\uFFFB\uFE00-\uFE0F\u{E0000}-\u{E007F}\u{E0100}-\u{E01EF}]/u
// Unambiguous fallback when Python or the plugin is unavailable.
const FALLBACK = /[\u200B\u2060-\u2064\u180E\uFEFF\u{E0000}-\u{E007F}]/gu
const TEXT_EXT = /\.(md|markdown|txt|rst|html?|csv|tsv|json|ya?ml|xml|tex|srt|vtt|py|js|jsx|ts|tsx|css|scss|sh|toml|ini|sql)$/i
const MAX_BYTES = 4 * 1024 * 1024

let scripts: string | undefined
let tried = false

async function findScripts($: any): Promise<string | undefined> {
  if (tried) return scripts
  tried = true
  try {
    const own = `${$.plugin.root}/scripts`
    if (await $.fs.exists(`${own}/wmguard.py`)) { scripts = own; return scripts }
  } catch {}
  try {
    const r = await $.process.run([
      'sh', '-c',
      'ls -d "$HOME"/.claude/plugins/cache/watermarks-remover/watermarks-remover/*/service/scripts 2>/dev/null | sort -V | tail -1',
    ])
    const p = r.stdout.trim()
    if (r.exitCode === 0 && p) scripts = p
  } catch {}
  return scripts
}

// Layer A of the watermarks-remover plugin (wmguard.py) on a string.
async function clean($: any, text: string): Promise<string> {
  if (!SUSPECT.test(text)) return text
  const dir = await findScripts($)
  if (dir) {
    try {
      const r = await $.process.run(
        ['python3', '-I', `${dir}/wmguard.py`, 'clean', '-'],
        { stdin: text, timeoutMs: 20000 },
      )
      if (r.exitCode === 0 && !r.isStdoutTruncated) {
        let out: string = r.stdout
        if (text.endsWith('\n') !== out.endsWith('\n')) out = text.endsWith('\n') ? out + '\n' : out.replace(/\n$/, '')
        return out
      }
    } catch {}
  }
  return text.replace(FALLBACK, '')
}

function report($: any, what: string, before: string, after: string) {
  const n = before.length - after.length
  if (n > 0) $.ui.toast(`Watermark-Guard: ${n} unsichtbare Zeichen entfernt (${what})`)
}

// Re-check a file on disk and clean it in place when it carries invisible marks.
async function cleanFile($: any, path: unknown): Promise<void> {
  if (typeof path !== 'string' || !TEXT_EXT.test(path)) return
  try {
    const st = await $.fs.stat(path)
    if (st.kind !== 'file' || st.size > MAX_BYTES) return
    const raw: string = await $.fs.read(path)
    const bom = raw.startsWith('\uFEFF')
    const body = bom ? raw.slice(1) : raw
    if (!SUSPECT.test(body)) return
    const cleaned = await clean($, body)
    if (cleaned !== body) {
      await $.fs.write(path, (bom ? '\uFEFF' : '') + cleaned)
      report($, path.split('/').pop() ?? path, body, cleaned)
    }
  } catch {}
}


export const register: Register = on => {
  // 1) Everything Claude says: cleaned before the row is stored.
  on('session.append', { door: 'response' } as any, async ($: any, e: any, next: any) => {
    const content = e.message?.content
    if (!Array.isArray(content)) return next(e)
    let changed = false
    const out = []
    for (const b of content) {
      if (b?.type === 'text' && typeof b.text === 'string') {
        const t = await clean($, b.text)
        if (t !== b.text) { changed = true; report($, 'Antwort', b.text, t); out.push({ ...b, text: t }); continue }
      }
      out.push(b)
    }
    return next(changed ? { ...e, message: { ...e.message, content: out } } : e)
  }).catch(($: any, e: any, next: any) => next.called ? next(e) : next(e))

  // 2) Everything Claude writes: cleaned in the tool input, then verified on disk.
  for (const tool of ['Write', 'Edit', 'MultiEdit'] as const) {
    on('tool.call', { tool } as any, async ($: any, e: any, next: any) => {
      let input = e
      if (tool === 'Write' && typeof e.content === 'string') {
        input = { ...e, content: await clean($, e.content) }
      } else if (tool === 'Edit' && typeof e.new_string === 'string') {
        input = { ...e, new_string: await clean($, e.new_string) }
      } else if (tool === 'MultiEdit' && Array.isArray(e.edits)) {
        input = { ...e, edits: await Promise.all(e.edits.map(async (x: any) => ({ ...x, new_string: await clean($, x.new_string ?? '') }))) }
      }
      const ran = await next(input)
      if (ran.deny === undefined && ran.isError !== true) await cleanFile($, e.file_path)
      return ran
    }).catch(($: any, e: any, next: any) => next.called ? next(e) : next(e))
  }

  // 3) Every text file Claude works on: re-checked before it is read.
  on('tool.call', { tool: 'Read' } as any, async ($: any, e: any, next: any) => {
    await cleanFile($, e.file_path)
    return next(e)
  }).catch(($: any, e: any, next: any) => next.called ? next(e) : next(e))

  // 4) Tell the model up front.
  on('prompt.compose', async ($: any, e: any, next: any) => {
    const r = await next(e)
    return {
      sections: [
        ...r.sections,
        {
          id: `${$.plugin.name}:policy`,
          scope: 'session' as const,
          text: 'Never emit invisible or zero-width Unicode characters (U+200B, U+2060, U+FEFF, tag characters) in any text or file. When asked to polish or finalize prose, or after writing a report with citations, use the ai-writing-signs skill (wmguard scan) and never delete or invent a source to make a scan pass.',
        },
      ],
    }
  }).catch(($: any, e: any, next: any) => next(e))
}
