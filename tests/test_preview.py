from preview import build_preview_html


def make_site(folder, html, files):
    (folder / "index.html").write_text(html)
    for name, content in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)


def test_backslashes_are_kept_exactly(tmp_path):
    """The old re.sub version crashed on \\d and turned \\n into a real line break."""
    js = r"const re = /\d+/; const s = 'a\nb';"
    make_site(tmp_path, '<script src="script.js"></script>', {"script.js": js})
    assert js in build_preview_html(tmp_path)


def test_any_local_css_and_js_name_is_inlined(tmp_path):
    make_site(
        tmp_path,
        '<link rel="stylesheet" href="./css/styles.css"><script defer src="app.js"></script>',
        {"css/styles.css": "body{color:red}", "app.js": "let a = 1;"},
    )
    html = build_preview_html(tmp_path)
    assert "<style>\nbody{color:red}\n</style>" in html
    assert "<script>\nlet a = 1;\n</script>" in html


def test_cdn_links_are_left_alone(tmp_path):
    cdn = '<script src="https://cdn.example.com/lib.js"></script>'
    make_site(tmp_path, cdn, {})
    assert build_preview_html(tmp_path) == cdn


def test_closing_script_tag_inside_js_is_escaped(tmp_path):
    make_site(tmp_path, '<script src="s.js"></script>', {"s.js": 'const t = "</script>";'})
    assert 'const t = "<\\/script>";' in build_preview_html(tmp_path)


def test_module_scripts_stay_modules(tmp_path):
    make_site(tmp_path, '<script type="module" src="m.js"></script>', {"m.js": "export {};"})
    assert '<script type="module">' in build_preview_html(tmp_path)


def test_files_outside_the_project_are_not_inlined(tmp_path):
    (tmp_path / "secret.js").write_text("SECRET")
    site = tmp_path / "site"
    site.mkdir()
    make_site(site, '<script src="../secret.js"></script>', {})
    assert "SECRET" not in build_preview_html(site)


def test_no_index_html_means_no_preview(tmp_path):
    assert build_preview_html(tmp_path) is None
