"""Printable CadQuery part generators for the Swing Optix camera mounts.

Every module exposes a `make_<part>(**overrides) -> cq.Workplane` function
returning a single valid solid sitting on the XY plane (`Z = 0`) in its print
orientation, with no side effects on import.
"""
