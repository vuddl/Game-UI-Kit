"""Forms, review pages and the signed approval ledger (design 01, 4.5 and 6.1).

Importing this package starts nothing. `gui.ask.approvals` is the read API the
gates use; `gui.ask.server` is the localhost server process, started by the main CLI
(`gui.py ask open <form>`, `gui.py review open --stage <stage>`); `py -3 -m
gui.ask serve ...` is only the entry of that detached process. The pending
question record is owned by gui.state.pending (one file, one journal).
"""
