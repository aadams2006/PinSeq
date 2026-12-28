// Fully external, fixed-seed source. Only P0, P1, P3 are driven.
module stress;
 bit clk, rst_n;
 bit [7:0] host, peer;
 wire [7:0] oe, pins, rx;
 tt_um_aadams_pinseq dut(host,rx,peer,pins,oe,1'b1,clk,rst_n);
 reg [31:0] seed = 32'h1234abcd;
 reg [24:0] image [0:63];
 reg [7:0] wanted;
 integer trials, n, i, j;
 task automatic step;
   #1; clk=1; #1; clk=0; #1;
 endtask
 task automatic draw;
   seed = seed ^ (seed << 13);
   seed = seed ^ (seed >> 17);
   seed = seed ^ (seed << 5);
 endtask
 task automatic send(input [24:0] word);
   integer k;
   for(k=0;k<5;k=k+1) begin
     host={3'b0,word[5*k+:5]}; step();
     host[5]=1; step(); host[5]=0; step();
   end
 endtask
 task automatic go;
   host=64; repeat(3) step(); host=0;
 endtask
 task automatic clear;
   host=128; repeat(4) step(); host=0; repeat(4) step();
 endtask
 initial begin
   repeat(4) step(); rst_n=1;
   for(trials=0;trials<1000;trials=trials+1) begin
     clear(); draw(); n=1+seed[3:0]; wanted=0;
     for(i=0;i<n;i=i+1) begin
       draw();
       image[i]={5'b0,6'b0,seed[11:8],1'b0,seed[12],seed[7:4]&4'hb,seed[3:0]};
       // Every sampled interval must last through both synchronization stages.
       if(image[i][19:10]<2) image[i][19:10]=2;
       send(image[i]);
     end
     go();
     for(i=0;i<n;i=i+1) begin
       draw(); peer[2]=seed[0];
       for(j=0;j<=image[i][19:10];j=j+1) begin
         if({pins[5:4],oe[3:0],pins[3:0]} !== {2'b01,image[i][7:0]})
           $fatal(1,"trial %d event %d cycle %d",trials,i,j);
         step();
       end
       if(image[i][8]) wanted={wanted[6:0],peer[2]};
       if(rx!==wanted) $fatal(1,"rx trial %d event %d",trials,i);
     end
     if(pins[5:4]!==0) $fatal;
   end
   $display("PASS 1000 seeded RTL transactions");
   clear(); send(25'h400011); go(); // branch to word zero while RX bit zero
   repeat(1048575) step();
   if(pins[5:4]!==1) $fatal;
   step();
   if(pins[5:4]!==2 || oe[3:0]!==0) $fatal;
   clear(); repeat(65) send(0); repeat(3) step();
   if(pins[5:4]!==2) $fatal;
   clear(); host=32; repeat(4) step(); host=0; repeat(4) step(); go();
   if(pins[5:4]!==2) $fatal;
   $display("PASS exact watchdog boundary, overflow and partial word");
   $finish;
 end
endmodule
