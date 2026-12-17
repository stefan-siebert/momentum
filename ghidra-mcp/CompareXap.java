import ghidra.app.script.GhidraScript;
import ghidra.app.decompiler.DecompInterface;
import ghidra.program.disassemble.Disassembler;
import ghidra.program.model.symbol.SourceType;
import java.nio.file.*;
import java.util.*;

public class CompareXap extends GhidraScript {
    public void run() throws Exception {
        var root=Path.of(getScriptArgs()[0]);
        var base=currentProgram.getMinAddress();
        boolean verify=getScriptArgs().length>1;
        boolean sam=currentProgram.getLanguageID().toString().startsWith("xap2:");
        var prefix=sam?"SamL98":"Thaelz";
        var entries=new LinkedHashMap<Integer,String>();
        int[] words={0x1e2c5,0x1e2d0,0x1690c,0x16928,0x16664,0x16673,0x16694,0x1b1};
        String[] names={"HandleNautilus1701ANCGetData","HandleNautilus1702ANCSetData","ReadAncRegister","WriteAndVerifyAncRegister","WriteAncRegisterPair","ReadAncRegisterByte","GetAncRegisterMask","InvokeVmTrap98"};
        for(int i=0;i<words.length;i++) entries.put(2*words[i],names[i]);
        var rows=Files.readAllLines(root.resolve("../disasm/nautilus-ghidra.tsv"));
        rows.remove(0);
        var decoder=Disassembler.getDisassembler(currentProgram,monitor,null);
        if(sam && currentProgram.getListing().getNumInstructions()==0){
            for(var a=base;a.compareTo(currentProgram.getMaxAddress())<0;a=a.add(2)){
                if(getInstructionContaining(a)==null) decoder.disassemble(a,null,false);
            }
        }
        int match=0,labels=0;
        var report=new StringBuilder("ID\tCall\tTarget\tDecoded target\tFunction\n");
        for(String row:rows){
            var r=row.split("\t");
            int offset=Integer.parseInt(r[3].substring(5),16);
            entries.put(offset,r[4]);
        }
        if(sam && !verify) for(var e:entries.entrySet()){
            var a=base.add(e.getKey());
            if(getInstructionAt(a)==null) continue;
            var fn=getFunctionAt(a);
            if(fn==null) fn=createFunction(a,e.getValue());
            if(fn!=null) fn.setName(e.getValue(),SourceType.USER_DEFINED);
        }
        for(String row:rows){
            var r=row.split("\t");
            var call=base.add(Integer.parseInt(r[2].substring(5),16));
            var target=base.add(Integer.parseInt(r[3].substring(5),16));
            var ins=getInstructionAt(call);
            if(!sam) {
                for(int k=0;k<2 && ins!=null && !ins.getFlowType().isCall();k++)
                    ins=getInstructionAt(ins.getAddress().add(2));
                if(ins!=null && !ins.getFlowType().isCall()) ins=null;
            }
            if(sam && !verify) currentProgram.getBookmarkManager().setBookmark(call,"Note","Nautilus",r[0]+" "+r[1]+" -> "+target);
            var f=getFunctionAt(target);
            if(f!=null && f.getName().equals(r[4])) labels++;
            var flows=ins==null?null:ins.getFlows();
            if(flows!=null && Arrays.asList(flows).contains(target)) match++;
            report.append(r[0]+"\t"+call+"\t"+target+"\t"+Arrays.toString(flows)+"\t"+(f==null?"-":f.getName())+"\n");
        }
        var dir=root.resolve("comparison");
        Files.writeString(dir.resolve(prefix+".tsv"),report);
        println("Matched calls "+match+"; names "+labels);
        var d=new DecompInterface();
        try{
            if(!d.openProgram(currentProgram)) throw new Exception(d.getLastMessage());
            var out=new StringBuilder();
            for(int w:words){
                var a=base.add(w*2);
                var f=getFunctionAt(a);
                out.append("// "+a+" "+entries.get(w*2)+"\n");
                if(f==null){out.append("// Missing function\n");continue;}
                var res=d.decompileFunction(f,20,monitor);
                out.append(res.decompileCompleted()?res.getDecompiledFunction().getC():"// "+res.getErrorMessage()).append("\n");
            }
            Files.writeString(dir.resolve(prefix+".c"),out);
        }finally{d.dispose();}
        println("Comparison complete "+prefix);
    }
}
