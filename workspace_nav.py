def workspace_nav(active):
    controls = []
    for name, role in [('Family', None), ('Worker', 'Therapist'), ('Admin', 'Owner')]:
        state = ' aria-current="page"' if name == active else ''
        if role:
            controls.append(f'<button type="submit" name="role" value="{role}"{state}>{name}</button>')
        else:
            controls.append(f'<a href="/"{state}>{name}</a>')
    return """<style>
.reviewbar{display:flex;align-items:center;justify-content:center;gap:16px;padding:8px;background:#40271e;color:white;font:600 15px/1.2 system-ui;flex-wrap:wrap}
.reviewbar form{display:flex;flex-wrap:nowrap;gap:4px;margin:0;align-items:center}
.reviewbar a,.reviewbar button{font:inherit;display:inline-block;background:transparent;color:#fff5df;text-decoration:none;border:1px solid #bf9982;border-radius:7px;padding:8px 13px;cursor:pointer;margin:0}
.reviewbar [aria-current=page]{background:#fae7c8;color:#42271e}
</style><div class="reviewbar" role="navigation" aria-label="Demo workspaces"><span>Temporary demo access</span><form method="post" action="/demo/seat">""" + ''.join(controls) + '</form></div>'
