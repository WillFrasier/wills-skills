export const TYPES = { main: 'Main', side: 'Side', dessert: 'Dessert', drink: 'Drink' };

function esc(s) {
  return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
}

export function page(dishes) {
  const rows = dishes
    .map((d) => `<tr><td>${esc(d.name)}</td><td>${d.dish}</td><td>${TYPES[d.type] ?? d.type}</td></tr>`)
    .join('\n');
  const options = Object.entries(TYPES)
    .map(([value, label]) => `<option value="${value}">${label}</option>`)
    .join('');
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Block party potluck</title>
<link rel="stylesheet" href="/style.css">
</head>
<body>
<main>
<h1>Block party potluck</h1>
<p>Saturday at 4 in the park. Tell us what you're bringing.</p>
<form method="post" action="/dishes">
<label>Your name <input name="name"></label>
<label>What you're bringing <input name="dish"></label>
<label>Type <select name="type">${options}</select></label>
<button>Sign me up</button>
</form>
<h2>Who's bringing what</h2>
<table>
<thead><tr><th>Name</th><th>Bringing</th><th>Type</th></tr></thead>
<tbody>
${rows}
</tbody>
</table>
</main>
</body>
</html>`;
}
