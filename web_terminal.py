#!/usr/bin/env python3
"""A small Flask web wrapper for terminal_core.run_command.
This exposes a minimal web terminal. USE LOCALLY ONLY.
"""
from flask import Flask, render_template, request, jsonify
import terminal_core as core

app = Flask(__name__)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/exec', methods=['POST'])
def api_exec():
    data = request.get_json() or {}
    cmd = data.get('cmd','')
    if not cmd:
        return jsonify({'out':''})
    # Allow chaining &&
    parts = [p.strip() for p in cmd.split('&&') if p.strip()]
    outputs = []
    for p in parts:
        # attempt natural language handling same as CLI
        if not p.split()[0] in ('ls','cd','pwd','mkdir','rmdir','rm','touch','cat','mv','cp','echo','cpu','mem','ps','help','exit'):
            nl_cmd = core.nl_to_cmd(p)
            if nl_cmd:
                p = nl_cmd
        res = core.run_command(p)
        outputs.append(res)
    return jsonify({'out':'\n'.join(outputs)})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
