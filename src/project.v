`default_nettype none
module tt_um_aadams_pinseq(
 input wire [7:0] ui_in, output wire [7:0] uo_out,
 input wire [7:0] uio_in, output wire [7:0] uio_out, output wire [7:0] uio_oe,
 input wire ena, clk, rst_n);

 // Commit only complete words. The count fences off uninitialized memory.
 reg [24:0] store [0:63];
 reg [19:0] staging;
 reg [2:0] chunk;
 reg [6:0] count;
 reg [5:0] pc;
 reg [24:0] op;
 reg [9:0] elapsed;
 reg [7:0] rx, iteration;
 reg [19:0] watchdog;
 reg busy, fault, prev_write, prev_run;
 reg [1:0] meta, pins;
 reg [7:0] host_meta, host;

 // Bundled data interface. Present data before raising the strobe.
 always @(posedge clk) begin
   if (!rst_n || !ena) begin
     host_meta <= 0; host <= 0; meta <= 0; pins <= 0;
   end else begin
     host_meta <= ui_in; host <= host_meta;
     meta <= uio_in[2:1]; pins <= meta;
   end
 end
 wire clear = !rst_n || !ena || host[7];
 wire write = host[5] && !prev_write;
 wire start = host[6] && !prev_run;
 wire loop_op = op[24];
 wire branch = !loop_op && op[22];
 wire control = loop_op || branch;
 wire jump = loop_op ? iteration < op[23:16] : branch && rx[0] == op[21];
 wire [6:0] next_pc = jump ? {1'b0,op[15:10]} : {1'b0,pc}+7'd1;
 wire [5:0] fetch = busy ? next_pc[5:0] : 6'd0;
 wire stalled = (op[9] && !pins[0]) || (op[20] && pins[1]) || (!control && op[21] && !pins[1]);
 wire [7:0] status_data = {count==64,prev_write,fault,busy,op[3:0]};
 assign uio_out = status_data;
 assign uio_oe = clear ? 8'b0 : {4'hf,op[7:4]};
 assign uo_out = rx;

 always @(posedge clk) begin
   if (clear) begin
     count <= 0; chunk <= 0; pc <= 0; elapsed <= 0;
     busy <= 0; prev_write <= 0; prev_run <= 0; rx <= 0;
     staging <= 0; op <= 0; fault <= 0; watchdog <= 0; iteration <= 0;
   end else begin
     prev_write <= host[5]; prev_run <= host[6];
     if (busy) begin
       watchdog <= watchdog + 1'b1;
       if (&watchdog || (control && jump && {1'b0,op[15:10]} >= count)) begin
         busy <= 0; fault <= 1; op <= 0;
       end else if (!control && stalled) begin
         elapsed <= 0;
       end else if (control || elapsed == op[19:10]) begin
         if (!control && op[8]) rx <= {rx[6:0], pins[1]};
         if (loop_op) iteration <= jump ? iteration + 8'd1 : 8'd0;
         elapsed <= 0;
         if (next_pc == count) busy <= 0;
         else begin
           pc <= fetch;
           op <= store[fetch];
         end
       end else elapsed <= elapsed+1'b1;
     end else if (!fault && write) begin
       if (count == 64 || start) begin
         fault <= 1; op <= 0;
       end else begin
         staging <= {host[4:0],staging[19:5]};
         if (chunk == 4) begin
           chunk <= 0;
           store[count[5:0]] <= {host[4:0],staging};
           count <= count+1'b1;
         end else chunk <= chunk+1'b1;
       end
     end else if (!fault && start) begin
       if (count == 0 || chunk != 0) begin
         fault <= 1; op <= 0;
       end else begin
         op <= store[fetch];
         busy <= 1; pc <= 0; elapsed <= 0; rx <= 0;
         watchdog <= 0; iteration <= 0;
       end
     end
   end
 end
 wire unused = &{1'b0,uio_in[7:3],uio_in[0]};
endmodule
`default_nettype wire
