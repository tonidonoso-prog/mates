"""Piper amb 2 fils i prioritat baixa: per defecte onnxruntime agafa tots els nuclis i el Mac del Toni queda saturat (21 des 2026)."""
import os

import onnxruntime

os.nice(15)
_Opcions = onnxruntime.SessionOptions


def _dos_fils():
    o = _Opcions()
    o.intra_op_num_threads, o.inter_op_num_threads = 2, 1
    return o


onnxruntime.SessionOptions = _dos_fils
