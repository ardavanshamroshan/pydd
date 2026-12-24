import { execFileSync } from 'node:child_process'
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { dirname, posix } from 'node:path'

export const repo = 'pydd'
export const title = repo
export const output = '../site'
export const head = []

function sidebar(fa) {
  function group(section, en, ir, entries) {
    return {
      section, text: fa ? ir : en, collapsed: false,
      items: entries.map(([path, label, persian]) => ({
        text: fa ? persian || label : label, link: (fa ? '/fa/' : '/') + path + '/'
      }))
    }
  }
  return [
    group('start', 'Setup', 'راه‌اندازی', [
      ['installation', 'Installation', 'نصب'], ['getting-started', 'Getting started', 'شروع کار']
    ]),
    group('examples', 'Examples', 'نمونه‌ها', [
      ['features', 'Features', 'امکانات'], ['demo', 'Live demo', 'دموی زنده']
    ]),
    group('frameworks-list', 'Frameworks', 'فریم‌ورک‌ها', [
      ['frameworks/fastapi', 'FastAPI'], ['frameworks/flask', 'Flask'], ['frameworks/django', 'Django']
    ]),
    group('reference', 'Reference', 'مرجع', [
      ['api', 'API reference', 'مرجع API'], ['upgrade', 'Upgrade guide', 'راهنمای ارتقا'],
      ['changelog', 'Changelog', 'تغییرات']
    ])
  ]
}
export const locales = {
  root: { label: 'English', lang: 'en-US', dir: 'ltr', themeConfig: { sidebar: sidebar(false) } },
  fa: {
    label: 'فارسی', lang: 'fa-IR', dir: 'rtl',
    themeConfig: {
      sidebar: sidebar(true), outline: { label: 'در این صفحه', level: [2, 3] },
      darkModeSwitchLabel: 'ظاهر', lightModeSwitchTitle: 'حالت روشن', darkModeSwitchTitle: 'حالت تاریک',
      sidebarMenuLabel: 'منو', returnToTopLabel: 'بازگشت به بالا', langMenuLabel: 'تغییر زبان',
      docFooter: { prev: 'قبلی', next: 'بعدی' }
    }
  }
}

// Keep the existing Markdown files, homepage, search metadata and bookmarked
// heading IDs. Only the article renderer changes.
function article(source, route, fa) {
  const html = readFileSync(output + route + 'index.html', 'utf8')
  const ids = [...html.matchAll(/<h[1-6] id="([^"]+)"/g)].map(m => m[1])
  const blocks = source.split(/(^```[^\n]*\n[\s\S]*?^```[ \t]*$)/m)
  const md = blocks.map((block, i) => {
    if (i % 2) return block
    return block
      .replace(/^(#{1,6} .+?)(?: \{#[^}]+\})?$/gm, (_, heading) => {
        if (!ids.length) throw Error('Missing heading id in ' + route)
        return heading + ' {#' + ids.shift() + '}'
      })
      .replace(/\]\(([-./\w]+)\.md(#[^)]*)?\)/g, (_, path, hash = '') =>
        '](' + posix.resolve(route, '..', path) + '/' + hash + ')')
      .replace(/^!!! (warning|note)(?: "(.+?)")?\n((?:    .*\n?)+)/gm, (_, kind, label, body) => {
        const name = label || (fa ? 'هشدار' : 'Warning')
        return '::: ' + (kind === 'note' ? 'info' : kind) + ' ' + name + '\n' +
          body.replace(/^    /gm, '') + '\n:::\n'
      })
      .replace(/^=== "pip"\n\n((?:    .*\n)+)\n=== "uv"\n\n((?:    .*\n)+)/gm, (_, pip, uv) => {
        const tab = (code, name) => code.replace(/^    /gm, '').replace('```bash', '```bash [' + name + ']')
        return '::: code-group\n\n' + tab(pip, 'pip') + '\n' + tab(uv, 'uv') + '\n:::\n'
      })
  }).join('')
  if (ids.length || /^(!!!|===) /m.test(md)) throw Error('Check Markdown conversion in ' + route)
  return md
}

export function prepare() {
  execFileSync('python3', ['-m', 'mkdocs', 'build', '--strict'], { cwd: '..', stdio: 'inherit' })
  for (const [locale, config] of Object.entries(locales)) {
    const fa = locale === 'fa'
    const entries = config.themeConfig.sidebar.flatMap(group => group.items)
    const source = '../docs/' + (fa ? 'fa' : 'en')
    for (const file of readdirSync(source, { recursive: true })) {
      if (file.endsWith('.md') && file !== 'index.md' &&
          !entries.some(({link}) => link === (fa ? '/fa/' : '/') + file.slice(0, -3) + '/')) {
        throw Error('Add ' + file + ' to the reader sidebar')
      }
    }
    for (const {link} of entries) {
      const file = 'pages' + link + 'index.md'
      const input = '../docs/' + (fa ? '' : 'en/') + link.slice(1, -1) + '.md'
      mkdirSync(dirname(file), { recursive: true })
      writeFileSync(file, article(readFileSync(input, 'utf8'), link, fa))
    }
  }
}
