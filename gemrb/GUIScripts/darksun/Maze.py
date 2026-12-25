# Dark Sun port: the module GemRB's FixEngineRoom action calls (Actions.cpp: RunFunction("Maze", "CustomizeArea")), its
# only stock action that runs Python. DSExpr does the work (task gpl-runtime-expressions).
import DSExpr


def CustomizeArea():
	DSExpr.Call()
