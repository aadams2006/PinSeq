"""Bounded safety checks with arbitrary instructions at each fetch."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

src = Path("src/project.v").read_text()
assert src.count("store[fetch]") == 2 and src.count("endmodule") == 1  
src = src.replace("store[fetch]", "arbitrary_word")
src = src.replace(" reg [24:0] store", " (* anyseq *) wire [24:0] arbitrary_word;\n reg [24:0] store")
properties = """
 reg valid = 0;
 always @(posedge clk) begin
    valid <= 1;
    if (valid) begin
        assert(count <= 64);
        assert(chunk < 5);
        if (busy) begin
            assert(!fault);
            assert(chunk == 0);
            assert({1'b0,pc} < count);
        end
        if (fault) assert(op[7:4] == 0);
        if ($past(clear)) begin
            assert(!busy && !fault && count == 0 && rx == 0);
            assert(op == 0);
        end
        if ($past(busy && !clear)) begin
            assert(count == $past(count));
            if ($past(&watchdog)) assert(fault && !busy);
        end
        if ($past(busy && stalled && !control && !clear && !(&watchdog))) begin
            assert(busy && op == $past(op) && elapsed == 0);
        end
    end
 end
"""
with TemporaryDirectory(dir=".") as tmp:
    path = Path(tmp)/"proof.v"
    path.write_text(src.replace("endmodule", properties+"\nendmodule"))
    subprocess.run(["yowasp-yosys", "-p",
        f"read_verilog -formal -sv {path}; prep -top tt_um_aadams_pinseq; "
        "async2sync; chformal -lower; dffunmap; opt_clean; sat -seq 24 -set-at 1 rst_n 0 -prove-asserts -verify"],
        check=True)
