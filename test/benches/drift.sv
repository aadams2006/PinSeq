`timescale 1ps/1ps
// Scale time so one core clock is 10,000 ps. Only frequency ratios matter.
module drift;
 bit clk, rst_n;
 bit [7:0] host;
 bit line = 1;
 wire [7:0] rx, pins, oe;
 tt_um_aadams_pinseq dut(host,rx,{5'b0,line,2'b0},pins,oe,1'b1,clk,rst_n);
 always #5000 clk = ~clk;
 reg [24:0] words[0:8];
 reg [7:0] payload, expected;
 integer i,j,ppm,phase,pattern,passes,period;
 initial begin
   $readmemh("receive.hex",words);
   repeat(4) @(negedge clk);
   rst_n=1;
   for(i=0;i<9;i=i+1) for(j=0;j<5;j=j+1) begin
     host={3'b0,words[i][j*5+:5]};
     repeat(2) @(negedge clk);
     host[5]=1; repeat(3) @(negedge clk);
     host[5]=0; repeat(3) @(negedge clk);
   end
   for(ppm=-80000;ppm<=80000;ppm=ppm+10000) begin
     passes=0;
     period=$rtoi(10000.0*12000000.0/(115200.0*(1.0+ppm/1000000.0))+0.5);
     for(phase=0;phase<4;phase=phase+1) for(pattern=0;pattern<5;pattern=pattern+1) begin
       case(pattern)
         0: payload=0;
         1: payload=255;
         2: payload=8'h55;
         3: payload=8'haa;
         default: payload=8'h53;
       endcase
       @(negedge clk); host=64;
       repeat(4) @(negedge clk); host=0;
       repeat(4) @(negedge clk);
       #(123+phase*2500);
       line=0; #(period);
       for(i=0;i<8;i=i+1) begin
         line=payload[i]; expected[7-i]=payload[i]; #(period);
       end
       line=1; #(period);
       if(pins[5:4]!==0) $fatal;
       if(rx===expected) passes=passes+1;
     end
     $display("DRIFT ppm=%0d success=%0d/20",ppm,passes);
     if(ppm>=-40000 && ppm<=40000 && passes!=20) $fatal;
   end
   $finish;
 end
endmodule
