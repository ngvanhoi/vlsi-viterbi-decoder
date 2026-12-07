module tb_viterbi_gls;

    reg         clk;
    reg         rstn;
    reg         viterbi_enable;
    reg  [15:0] input_data;
    wire [7:0]  output_data;
    wire        output_done;

    viterbi_top dut (
        .clk            (clk),
        .rstn           (rstn),
        .viterbi_enable (viterbi_enable),
        .input_data     (input_data),
        .output_data    (output_data),
        .output_done    (output_done)
    );

`ifdef USE_SDF
    initial begin
        $sdf_annotate("./asic/results/viterbi_top_pnr.sdf", dut, , , "MAXIMUM");
    end
`endif

`ifndef CLK_HALF_NS
    `define CLK_HALF_NS 2.5
`endif
`ifndef SAMPLE_WAIT_NS
    `define SAMPLE_WAIT_NS (`CLK_HALF_NS - 0.5)
`endif

    // Configurable clock (default 200 MHz: 5.0 ns period) for gate-level timing & power
    initial begin
        clk = 1'b0;
        forever #(`CLK_HALF_NS) clk = ~clk;
    end

    integer sim_cycles;
    initial begin
        sim_cycles = 0;
        forever begin
            @(posedge clk);
            sim_cycles = sim_cycles + 1;
            if (sim_cycles >= 600000) begin
                $display("FAIL: GLS WATCHDOG TIMEOUT at cycle %0d", sim_cycles);
                $finish;
            end
        end
    end

    integer clean_pass, clean_fail;
    integer err_pass, err_fail;
    integer corner_pass, corner_fail;
    integer total_fail;

    task run_frame;
        input  [15:0] cw;
        input  [7:0]  exp_out;
        output        ok;
        integer k;
        begin
            ok = 1'b1;
            @(negedge clk);
            rstn           = 1'b1;
            viterbi_enable = 1'b1;
            input_data     = cw;
            #(`SAMPLE_WAIT_NS);
            if (output_done !== 1'b0) ok = 1'b0;
            @(posedge clk);

            @(negedge clk);
            viterbi_enable = 1'b0;
            input_data     = cw;
            #(`SAMPLE_WAIT_NS);
            if (output_done !== 1'b0) ok = 1'b0;
            @(posedge clk);

            for (k = 0; k < 8; k = k + 1) begin
                @(negedge clk);
                viterbi_enable = 1'b0;
                input_data     = 16'h0000;
                #(`SAMPLE_WAIT_NS);
                if (output_done !== 1'b0) ok = 1'b0;
                @(posedge clk);
            end

            @(negedge clk);
            viterbi_enable = 1'b0;
            input_data     = 16'h0000;
            #(`SAMPLE_WAIT_NS);
            if (output_done !== 1'b1 || output_data !== exp_out) ok = 1'b0;
            @(posedge clk);
        end
    endtask

    integer fd_out, fd_in, fd_err;
    integer rc1, rc2, idx;
    reg [15:0] tmp_cw, corrupt_cw;
    reg [7:0]  tmp_msg, orig_msg, exp_msg;
    reg        f_ok, c_ok;
    integer    cyc;

    initial begin
        clean_pass  = 0; clean_fail  = 0;
        err_pass    = 0; err_fail    = 0;
        corner_pass = 0; corner_fail = 0;

        $dumpfile("sim/gls_activity.vcd");
        $dumpvars(0, dut);
        $dumpoff;

        // Initial async reset
        rstn           = 1'b0;
        viterbi_enable = 1'b0;
        input_data     = 16'h0000;
        #2.0;
        if (output_done !== 1'b0 || output_data !== 8'h00) corner_fail = corner_fail + 1;
        else corner_pass = corner_pass + 1;
        @(posedge clk);

        // Dump VCD across 256 clean frames for realistic layout activity power
        $dumpon;
        fd_out = $fopen("tb/output.txt", "r");
        fd_in  = $fopen("tb/input.txt", "r");
        if (fd_out == 0 || fd_in == 0) begin
            $display("FAIL: Cannot open tb/output.txt or tb/input.txt");
            $finish;
        end
        idx = 0;
        while (!$feof(fd_out) || !$feof(fd_in)) begin
            rc1 = $fscanf(fd_out, "%h\n", tmp_cw);
            rc2 = $fscanf(fd_in,  "%h\n", tmp_msg);
            if (rc1 == 1 && rc2 == 1) begin
                run_frame(tmp_cw, tmp_msg, f_ok);
                if (f_ok) clean_pass = clean_pass + 1;
                else begin
                    clean_fail = clean_fail + 1;
                    if (clean_fail <= 5) $display("FAIL GLS clean idx=%0d cw=0x%04X exp=0x%02X got=0x%02X", idx, tmp_cw, tmp_msg, output_data);
                end
                idx = idx + 1;
            end
        end
        $fclose(fd_out);
        $fclose(fd_in);
        $dumpoff;

        // 34,816 error vectors
        fd_err = $fopen("tb/error_vectors.txt", "r");
        if (fd_err == 0) begin
            $display("FAIL: Cannot open tb/error_vectors.txt");
            $finish;
        end
        while (!$feof(fd_err)) begin
            rc1 = $fscanf(fd_err, "%h %h %h\n", orig_msg, corrupt_cw, exp_msg);
            if (rc1 == 3) begin
                run_frame(corrupt_cw, exp_msg, f_ok);
                if (f_ok) err_pass = err_pass + 1;
                else begin
                    err_fail = err_fail + 1;
                    if (err_fail <= 5) $display("FAIL GLS err cw=0x%04X exp=0x%02X got=0x%02X", corrupt_cw, exp_msg, output_data);
                end
            end
        end
        $fclose(fd_err);

        // Corner: continuous viterbi_enable=1 (II=11) + mid-decode async reset
        c_ok = 1'b1;
        for (cyc = 0; cyc < 2; cyc = cyc + 1) begin
            tmp_cw  = (cyc == 0) ? 16'hEF52 : 16'hDAAA;
            tmp_msg = (cyc == 0) ? 8'h9A   : 8'hFF;
            @(negedge clk); viterbi_enable = 1'b1; input_data = tmp_cw; @(posedge clk);
            @(negedge clk); viterbi_enable = 1'b1; input_data = tmp_cw; @(posedge clk);
            repeat (8) begin
                @(negedge clk); viterbi_enable = 1'b1; input_data = 16'h5A5A; @(posedge clk);
            end
            @(negedge clk); viterbi_enable = 1'b1; input_data = 16'hFFFF; #(`SAMPLE_WAIT_NS);
            if (output_done !== 1'b1 || output_data !== tmp_msg) c_ok = 1'b0;
            @(posedge clk);
        end
        @(negedge clk); viterbi_enable = 1'b0; input_data = 16'h0000; @(posedge clk);
        if (c_ok) corner_pass = corner_pass + 1; else corner_fail = corner_fail + 1;

        // Directed tie-break 16'hFFFF -> 8'h92
        run_frame(16'hFFFF, 8'h92, f_ok);
        if (f_ok) corner_pass = corner_pass + 1; else corner_fail = corner_fail + 1;

        total_fail = clean_fail + err_fail + corner_fail;
        $display("=== GLS SUMMARY (200 MHz, SDF) ===");
        $display("Clean:   PASS=%0d FAIL=%0d", clean_pass, clean_fail);
        $display("Error:   PASS=%0d FAIL=%0d", err_pass, err_fail);
        $display("Corners: PASS=%0d FAIL=%0d", corner_pass, corner_fail);
        $display("TOTAL FAIL: %0d", total_fail);
        if (total_fail == 0) $display("GLS ALL TESTS PASSED");
        else $display("GLS FAILED");
        $finish;
    end

endmodule
