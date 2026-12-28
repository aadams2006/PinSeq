// Read decimal vectors generated from uncompressed events by ml/replay.py.
module boundary;
 bit clk, rst_n;
 bit [7:0] host;
 wire [7:0] oe, pins, rx;
 wire [7:0] peer = (pins & oe) | ~oe;
 tt_um_aadams_pinseq dut(host,rx,peer,pins,oe,1'b1,clk,rst_n);
 integer file, cases, n, cycles, trial, t, i, j;
 reg [24:0] word;
 reg [7:0] expected_pins, expected_rx;
 task automatic step;
   #1; clk=1; #1; clk=0; #1;
 endtask
 initial begin
   file = $fopen("vectors.txt","r");
   if (file==0) $fatal(1,"missing file");
   if ($fscanf(file,"%d",cases)!=1) $fatal(1,"missing count");
   if (cases<1) $fatal(1,"missing cases");
   for(trial=0;trial<cases;trial=trial+1) begin
     rst_n=0; host=0; repeat(4) step(); rst_n=1; repeat(4) step();
     if($fscanf(file,"%d%d",n,cycles)!=2) $fatal(1,"short header");
     if(n<1 || n>64 || cycles<1) $fatal(1,"bad header");
     for(i=0;i<n;i=i+1) begin
       if($fscanf(file,"%d",word)!=1) $fatal(1,"missing word");
       for(j=0;j<5;j=j+1) begin
         host={3'b0,word[5*j+:5]}; step(); host[5]=1; step(); host[5]=0; step();
       end
     end
     host=64; repeat(3) step(); host=0;
     if(pins[7] !== (n==64)) $fatal(1,"bad FULL flag");
     for(t=0;t<cycles;t=t+1) begin
       if($fscanf(file,"%d%d",expected_pins,expected_rx)!=2) $fatal(1,"short trace");
       if({pins[5:4],oe[3:0],pins[3:0]} !== {2'b01,expected_pins})
         $fatal(1,"case %d clock %d output mismatch",trial,t);
       step();
       if(rx !== expected_rx) $fatal(1,"case %d clock %d RX mismatch",trial,t);
     end
     if(pins[5:4]!==0) $fatal(1,"case %d incorrect stop",trial);
   end
   $display("PASS %d selected RTL images",cases);
   $finish;
 end
endmodule
