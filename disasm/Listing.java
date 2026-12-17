import ghidra.app.script.GhidraScript;
import ghidra.program.disassemble.Disassembler;
import java.nio.file.*;
public class Listing extends GhidraScript {
    public void run() throws Exception {
        var decoder = Disassembler.getDisassembler(currentProgram, monitor, null);
        var base = currentProgram.getMinAddress();
        var end = currentProgram.getMaxAddress();
        int errors = 0;
        for (var a = base; a.compareTo(end)<0; a=a.add(2)) {
            if (getInstructionAt(a)==null) decoder.disassemble(a,null,false);
            if (getInstructionAt(a)==null) errors++;
        }
        for (String line : Files.readAllLines(Path.of(getScriptArgs()[0]))) {
            int word = Integer.parseInt(line.substring(0,6),16);
            setEOLComment(base.add(2L*word),line);
        }
        println("Undecoded words: "+errors);
    }
}
