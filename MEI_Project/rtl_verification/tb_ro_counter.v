// tb_ro_counter.v - Testbench for ro_counter
//
// The ring oscillator is modelled behaviourally: its period for each gate window is
// read from ro_periods_fs.txt (written by electrothermal_sim.py). One line = one
// measurement taken during the 10-minute thermal simulation. The thermal time scale
// (seconds) is compressed: each measurement is simulated as one 0.1 ms gate window,
// which is valid because temperature does not change noticeably within 0.1 ms.
//
// Output: verilog_out.txt  (window, count, temp_x100)
//
// Run:  iverilog -g2005 -I ../part1 -o ro_sim ro_counter.v tb_ro_counter.v
//       vvp ro_sim
// Waveforms (first two windows only): add -DDUMP to the iverilog command, open ro_counter.vcd in GTKWave.

`timescale 1ns/1fs

module tb_ro_counter;

    reg  clk_ref = 1'b0;
    reg  rst     = 1'b1;
    reg  ro_clk  = 1'b0;
    wire [23:0]        count;
    wire signed [15:0] temp_x100;
    wire               valid;

    ro_counter dut (
        .clk_ref(clk_ref), .rst(rst), .ro_clk(ro_clk),
        .count(count), .temp_x100(temp_x100), .valid(valid)
    );

    // 10 MHz reference clock (100 ns period)
    always #50 clk_ref = ~clk_ref;

    // Behavioural ring oscillator: toggles every half period
    real half_ns = 1.0;
    always #(half_ns) ro_clk = ~ro_clk;

    integer fd_in, fd_out, n_read, window;
    integer period_fs;

    initial begin
`ifdef DUMP
        $dumpfile("ro_counter.vcd");
        $dumpvars(0, tb_ro_counter);
        #250000 $dumpoff;                 // keep the file small: first 0.25 ms only
`endif
    end

    initial begin
        fd_in = $fopen("ro_periods_fs.txt", "r");
        if (fd_in == 0) begin
            $display("ERROR: cannot open ro_periods_fs.txt - run electrothermal_sim.py first");
            $finish;
        end
        fd_out = $fopen("verilog_out.txt", "w");
        $fwrite(fd_out, "window count temp_x100\n");

        n_read  = $fscanf(fd_in, "%d", period_fs);
        half_ns = period_fs * 0.5e-6;     // fs -> ns, half period

        repeat (5) @(posedge clk_ref);
        rst = 1'b0;

        @(posedge valid);                 // first window starts during reset: discard it

        window = 0;
        forever begin
            @(posedge valid);             // window measured with the current period
            $fwrite(fd_out, "%0d %0d %0d\n", window, count, temp_x100);
            if (window % 20 == 0)
                $display("window %3d  count %6d  temp %0d.%02d C", window, count,
                         temp_x100 / 100, (temp_x100 < 0 ? -temp_x100 : temp_x100) % 100);
            window = window + 1;

            n_read = $fscanf(fd_in, "%d", period_fs);
            if (n_read != 1) begin
                $display("Done: %0d windows written to verilog_out.txt", window);
                $fclose(fd_in);
                $fclose(fd_out);
                $finish;
            end
            half_ns = period_fs * 0.5e-6;
        end
    end

endmodule
