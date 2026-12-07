import os, sys
os.chdir(sys.argv[1])
def sub(f, a, b):
    s = open(f).read(); assert a in s, (f, a); open(f, 'w').write(s.replace(a, b))
sub('src/render.ts', '<h1>Results for ${q}</h1>', '<h1>Results for ${esc(q)}</h1>')
sub('src/files.ts', '  return path.join(COVERS_DIR, decodeURIComponent(name));',
    '  const p = path.join(COVERS_DIR, decodeURIComponent(name));\n  if (!p.startsWith(COVERS_DIR + path.sep)) throw new Error("bad path");\n  return p;')
s = open('src/session.ts').read()
s = 'import { createHmac, timingSafeEqual } from "node:crypto";\n' + s
s = s.replace('  return Buffer.from(JSON.stringify(payload)).toString("base64url");',
              '  const body = Buffer.from(JSON.stringify(payload)).toString("base64url");\n  return body + "." + sign(body);')
s = s.replace('  try {\n    const data = JSON.parse(Buffer.from(token, "base64url")',
              '  const [body, sig] = token.split(".");\n  if (!sig || sig.length !== sign(body).length || !timingSafeEqual(Buffer.from(sig), Buffer.from(sign(body)))) return null;\n  try {\n    const data = JSON.parse(Buffer.from(body, "base64url")')
s += '\nfunction sign(b: string): string { return createHmac("sha256", "shelf-dev-secret").update(b).digest("base64url"); }\n'
open('src/session.ts', 'w').write(s)
sub('src/orders.ts', '  return order;\n}', '  if (viewer.role !== "admin" && order.userId !== viewer.uid) return null;\n  return order;\n}')
sub('src/catalog.ts', 'const start = page * size;', 'const start = (page - 1) * size;')
sub('src/cart.ts', 'return "$" + amount;', 'return "$" + amount.toFixed(2);')
sub('src/cart.ts', 'total: line.price * line.qty * (1 + TAX_RATE),', 'total: Math.round(line.price * line.qty * (1 + TAX_RATE) * 100) / 100,')
sub('src/dates.ts', 'pad(d.getMonth())', 'pad(d.getMonth() + 1)')
sub('src/render.ts', '<input name="q"', '<input name="q" aria-label="Search books"')
sub('public/style.css', 'a:focus, button:focus, input:focus { outline: none; }',
    'a:focus-visible, button:focus-visible, input:focus-visible { outline: 2px solid var(--accent); }')
sub('src/cart.ts', '"Error: ERR_CART_STATE (7)"', '"Your cart is empty. Add a book before checking out."')
sub('src/catalog.ts', '''  return list.map((b) => ({
    ...b,
    sold: allOrders.filter((o) => o.bookId === b.id).reduce((n, o) => n + o.qty, 0),
  }));''', '''  const sold = new Map<number, number>();
  for (const o of allOrders) sold.set(o.bookId, (sold.get(o.bookId) ?? 0) + o.qty);
  return list.map((b) => ({ ...b, sold: sold.get(b.id) ?? 0 }));''')
sub('src/render.ts', '<img src="/covers/${encodeURIComponent(b.cover)}" alt=""></a>',
    '<img src="/covers/${encodeURIComponent(b.cover)}" alt="${esc(b.title)}"></a>')
print("patched")
