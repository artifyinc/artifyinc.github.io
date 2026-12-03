# artifyinc.github.io

Source of https://artifyapp.com (GitHub Pages, published from `master`).

- `index.html` and the `*-privacy.html` pages are written by hand.
- The blog (`/blog/`) is generated. Edit the sources in `_blog/posts/<slug>/` (`post.json` for what every language shares, one `<lang>.html` per language), then run:

  ```sh
  python3 _blog/build.py           # writes blog/, the latest-posts list in index.html and sitemap.xml
  python3 _blog/build.py --check   # fails if the committed pages differ from the sources
  ```

  Needs only Python 3. Commit the sources and the generated pages together. Languages and their interface text are in `LANGS` at the top of `_blog/build.py`.
