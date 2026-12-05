// 生成 Capacitor 使用的 www 目录：把页面、脚本与第三方库本地化，避免依赖外部 CDN。
import { cp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '..');
const outDir = path.join(root, 'www');

const CDN_MAP = new Map([
    ['https://cdn.tailwindcss.com', '/vendor/tailwind-play.js'],
    ['https://unpkg.com/vue@3/dist/vue.global.prod.js', '/vendor/vue.global.prod.js'],
    ['https://cdn.jsdelivr.net/npm/marked/marked.min.js', '/vendor/marked.min.js'],
    ['https://cdn.jsdelivr.net/npm/dompurify@3.0.6/dist/purify.min.js', '/vendor/purify.min.js'],
    ['https://cdn.jsdelivr.net/npm/sortablejs@latest/Sortable.min.js', '/vendor/Sortable.min.js'],
    ['https://cdn.jsdelivr.net/npm/daisyui@4.7.2/dist/full.min.css', '/vendor/daisyui.full.min.css'],
    ['https://cdn.jsdelivr.net/npm/localforage@1.10.0/dist/localforage.min.js', '/vendor/localforage.min.js'],
    ['https://cdn.jsdelivr.net/npm/jquery@3.7.1/dist/jquery.min.js', '/vendor/jquery.min.js']
]);

// Google Fonts 在国内网络下不可用，主题样式已内置同族字体回退，直接移除链接。
const GOOGLE_FONT_PATTERNS = [
    /[ \t]*<link[^>]*fonts\.googleapis\.com[^>]*>\r?\n?/g,
    /[ \t]*<link[^>]*fonts\.gstatic\.com[^>]*>\r?\n?/g
];

const rewrite = (text) => {
    let output = text;
    for (const [from, to] of CDN_MAP) output = output.split(from).join(to);
    for (const pattern of GOOGLE_FONT_PATTERNS) output = output.replace(pattern, '');
    return output;
};

const copyDir = async (from, to) => {
    if (!existsSync(from)) throw new Error(`缺少目录：${from}`);
    await cp(from, to, { recursive: true });
};

const rewriteFile = async (file) => {
    const source = await readFile(file, 'utf8');
    const next = rewrite(source);
    if (next !== source) await writeFile(file, next, 'utf8');
};

await rm(outDir, { recursive: true, force: true });
await mkdir(outDir, { recursive: true });

for (const name of ['index.html', 'LICENSE']) {
    await cp(path.join(root, name), path.join(outDir, name));
}
for (const dir of ['assets', 'character', 'novel', 'vendor']) {
    await copyDir(path.join(root, dir), path.join(outDir, dir));
}

const htmlFiles = ['index.html', 'character/index.html', 'novel/index.html'];
const jsFiles = ['assets/js/data-services.js'];
for (const file of [...htmlFiles, ...jsFiles]) {
    await rewriteFile(path.join(outDir, file));
}

const leftovers = [];
for (const file of [...htmlFiles, ...jsFiles]) {
    const text = await readFile(path.join(outDir, file), 'utf8');
    for (const [from] of CDN_MAP) {
        if (text.includes(from)) leftovers.push(`${file} 仍引用 ${from}`);
    }
    if (/fonts\.(googleapis|gstatic)\.com/.test(text)) leftovers.push(`${file} 仍引用 Google Fonts`);
}
if (leftovers.length) {
    console.error(leftovers.join('\n'));
    process.exit(1);
}

console.log(`www 构建完成：${outDir}`);
