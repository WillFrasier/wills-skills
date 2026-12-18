# product-designer

A senior product designer and customer advocate: decides what a page or card should show, reviews UI changes against what users need, critiques screenshots and mocks, and interviews you to build a page brief. Requires [`ux-wisdom`](../ux-wisdom/SKILL.md); shares its product context with [`copy-writer`](../copy-writer/SKILL.md).

## Your design folder

`product-designer` and `copy-writer` share one folder in your product repo, `./design/` by default:

```
design/
  context.md     product, audience, roles, vocabulary, voice, research links
  pages/         one brief per page, built by product-designer's Interview mode
  wisdom.md      product-specific lessons, which override ux-wisdom
```

`product-designer` offers to create it on first use. Briefs version with the UI they describe, so update a page's brief in the same PR that changes the page. Lessons learned in a session are proposed to `design/wisdom.md` for your approval; a lesson that recurs across products is promoted to `ux-wisdom` by a PR to this repo.
