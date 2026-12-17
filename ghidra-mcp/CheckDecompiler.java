import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;

public class CheckDecompiler extends GhidraScript {
    public void run() throws Exception {
        var decompiler = new DecompInterface();
        try {
            if (!decompiler.openProgram(currentProgram))
                throw new Exception(decompiler.getLastMessage());
            for (long offset : new long[]{0x3c58a, 0x3d180, 0x2d218}) {
                var function = getFunctionAt(toAddr(offset));
                if (function == null) throw new Exception("Missing function at " + toAddr(offset));
                var result = decompiler.decompileFunction(function, 30, monitor);
                if (!result.decompileCompleted() || result.getDecompiledFunction() == null)
                    throw new Exception(result.getErrorMessage());
                println("Decompiler OK " + function.getName() + "\n" + result.getDecompiledFunction().getC());
            }
        } finally {
            decompiler.dispose();
        }
    }
}
