// Disassemble the whole loaded block and write "ADDR  BYTES  INSTRUCTION" lines to a file.
// Used with analyzeHeadless -postScript DumpDisasm.java <out_file>.
// Starts at the block's first address (flow-following), then sweeps any still-undefined byte.
import java.io.PrintWriter;

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.CodeUnit;
import ghidra.program.model.listing.Instruction;

public class DumpDisasm extends GhidraScript {
    @Override
    protected void run() throws Exception {
        Address start = currentProgram.getMinAddress();
        Address end = currentProgram.getMaxAddress();
        for (Address a = start; a != null && a.compareTo(end) <= 0; a = a.next()) {
            if (getInstructionContaining(a) == null && getDataContaining(a) == null) {
                disassemble(a);
            }
        }
        try (PrintWriter out = new PrintWriter(getScriptArgs()[0])) {
            for (CodeUnit cu : currentProgram.getListing().getCodeUnits(start, true)) {
                StringBuilder hex = new StringBuilder();
                for (byte b : cu.getBytes()) hex.append(String.format("%02x ", b & 0xff));
                String text = (cu instanceof Instruction) ? cu.toString() : "db";
                out.printf("%s  %-12s %s%n", cu.getMinAddress(), hex.toString().trim(), text);
            }
        }
    }
}
