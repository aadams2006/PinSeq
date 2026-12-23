module tb;
 bit clk, rst_n;
 bit [7:0] host;
 wire [7:0] oe, data, rx;
 bit miso, ack, stretch;
 wire [7:0] bus = (data & oe) | (~oe & {5'b11111,miso & ~ack,~stretch,1'b1});
 tt_um_aadams_pinseq dut(host,rx,bus,data,oe,1'b1,clk,rst_n);
 reg [24:0] mem [0:63];
 task automatic tick;
   #1; clk=1; #1; clk=0; #1;
 endtask
 task automatic load(input string filename,input integer n);
   host=128; tick(); host=0; tick();
   $readmemh(filename,mem,0,n-1);
   for(integer i=0;i<n;i++) for(integer j=0;j<5;j++) begin
     host={3'b000,mem[i][5*j+:5]}; tick();
     host[5]=1; tick(); tick(); host[5]=0; tick();
   end
   host=64; repeat(3) tick(); host=0;
 endtask
 task automatic check_event(input integer cycles,input bit [7:0] mask,input bit [7:0] value);
   repeat(cycles) begin
     if ((oe&15)!==mask || (data&15)!==value || !dut.busy) $fatal(1,"unexpected pins %x %x",oe,data);
     tick();
   end
 endtask
 localparam bit [7:0] TX=8'h96, RX=8'h3d, ADDR=8'ha0;
 localparam bit [10:0] FRAME={1'b1,8'h53,2'b01};
 initial begin
   tick(); rst_n=1; miso=1;
   load("uart.hex",11);
   for(integer i=0;i<11;i++) check_event(104,1,{7'b0,FRAME[i]});
   if(dut.busy || !bus[0]) $fatal;
   $display("PASS UART");
   load("spi.hex",19);
   check_event(6,11,8);
   for(integer i=7;i>=0;i--) begin
     miso=RX[i];
     check_event(6,11,{7'b0,TX[i]});
     check_event(6,11,{6'b0,1'b1,TX[i]});
   end
   check_event(6,11,0); check_event(6,11,8);
   if(dut.busy || rx!=RX) $fatal;
   $display("PASS SPI");
   miso=1;
   for(integer pass=0;pass<2;pass++) begin
     load("probe.hex",32);
     check_event(60,4,0);
     for(integer i=7;i>=0;i--) begin
       repeat(60) begin if(bus[1] || (data&15)!=0) $fatal; tick(); end
       if(i==5) begin stretch=1; check_event(70,ADDR[i]?0:4,0); stretch=0; check_event(62,ADDR[i]?0:4,0); end
       else check_event(62,ADDR[i]?0:4,0);
     end
     check_event(6,6,0); ack=(pass==0); check_event(54,2,0); check_event(62,0,0);
     check_event(6,2,0); ack=0; check_event(54,6,0);
     check_event(62,4,0); check_event(60,0,0);
     if(dut.busy || rx[0]!=pass[0] || (oe&15)!=0) $fatal;
   end
   $display("PASS I2C ACK, NACK and stretch");
   load("uart.hex",11); rst_n=0; tick();
   if(oe!=0 || dut.busy || rx!=0) $fatal;
   $display("PASS reset"); $finish;
 end
endmodule
