"""One file per `Client` method.

Each module holds exactly one public method (plus, where they are inseparable,
its private helpers — `stop.py` carries `_do_stop`/`_hard_stop`, `run.py` the
`_run_idle` it drives) as a plain function whose `self` is annotated `Client`;
`client/__init__.py` assembles the class from them. `_inputs.py` holds the
media-argument normalizers the document-family senders share.
"""
