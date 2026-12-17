import ghidra.app.script.GhidraScript;
public class CheckMomentum extends GhidraScript {
    public void run() throws Exception {
        if (!currentProgram.getLanguageID().toString().equals("xap:LE:32:default")
            || currentProgram.getListing().getNumInstructions()!=127326
            || getInstructionAt(toAddr(0x3b746))==null)
            throw new Exception("Unexpected Momentum listing");
        println("Momentum XAP OK");
    }
}
