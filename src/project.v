`default_nettype none
module tt_um_aadams_pinseq(
 input wire [7:0] ui_in, output wire [7:0] uo_out,
 input wire [7:0] uio_in, output wire [7:0] uio_out, output wire [7:0] uio_oe,
 input wire ena, clk, rst_n);
 reg [19:0] program_mem [0:31];
 reg [14:0] staging;
 reg [1:0] chunk;
 reg [5:0] count;
 reg [4:0] pc;
 reg [9:0] elapsed;
 reg [7:0] rx;
 reg busy, prev_write, prev_run;
 reg [1:0] meta, pins;
 wire [19:0] op = program_mem[pc];
 reg [3:0] held_data, held_oe;
 wire clear = !rst_n || !ena || ui_in[7];
 assign uio_out = {4'b0, held_data};
 assign uio_oe = clear ? 8'b0 : {4'b0, held_oe};
 assign uo_out = rx;
 always @(posedge clk) begin
   if (clear) begin
     count <= 0; chunk <= 0; pc <= 0; elapsed <= 0;
     busy <= 0; prev_write <= 0; prev_run <= 0; rx <= 0;
     staging <= 0; held_data <= 0; held_oe <= 0; meta <= 0; pins <= 0;
   end else begin
     prev_write <= ui_in[5]; prev_run <= ui_in[6];
     meta <= uio_in[2:1]; pins <= meta;
     if (busy) begin
       if (op[9] && !pins[0]) begin
         elapsed <= 0;
       end else if (elapsed == op[19:10]) begin
           if (op[8]) rx <= {rx[6:0], pins[1]};
           elapsed <= 0;
           if ({1'b0,pc}+6'd1 == count) begin
             held_data <= op[3:0]; held_oe <= op[7:4]; busy <= 0;
           end else begin
             pc <= pc+1'b1;
             {held_oe,held_data} <= program_mem[pc+5'd1][7:0];
           end
       end else elapsed <= elapsed+1'b1;
     end else if (ui_in[5] && !prev_write && count < 32) begin
       staging <= {ui_in[4:0],staging[14:5]};
       chunk <= chunk+1'b1;
       if (chunk == 3) begin
         program_mem[count[4:0]] <= {ui_in[4:0],staging};
         count <= count+1'b1;
       end
     end else if (ui_in[6] && !prev_run && count != 0 && chunk == 0) begin
       {held_oe,held_data} <= program_mem[0][7:0];
       busy <= 1; pc <= 0; elapsed <= 0; rx <= 0;
     end
   end
 end
 wire unused = &{1'b0,uio_in[7:3],uio_in[0]};
endmodule
`default_nettype wire
