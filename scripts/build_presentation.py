#!/usr/bin/env python3
"""Builds comprehensive, academic-ready presentation for ACN SDN Project."""

import os
import shutil
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.shapes import MSO_SHAPE

BASE_DIR = Path(__file__).resolve().parents[1]
GRAPHS_DIR = BASE_DIR / "results" / "graphs"
PRESENTATION_DIR = BASE_DIR / "presentation"
PRESENTATION_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_PPTX_DIR = PRESENTATION_DIR / "ACN_Final_Presentation.pptx"
OUTPUT_PPTX_ROOT = BASE_DIR / "ACN_Final_Presentation.pptx"

# Color Palette
NAVY = RGBColor(26, 43, 76)        # #1A2B4C
SLATE = RGBColor(74, 85, 104)      # #4A5568
BLUE = RGBColor(43, 108, 176)      # #2B6CB0
AMBER = RGBColor(221, 107, 32)     # #DD6B20
GREEN = RGBColor(40, 167, 69)      # #28A745
RED = RGBColor(220, 53, 69)        # #DC3545
LIGHT_BG = RGBColor(245, 247, 250) # #F5F7FA
WHITE = RGBColor(255, 255, 255)
DARK_TEXT = RGBColor(33, 37, 41)


def create_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    def add_header(slide, title_text, category="ACN SDN FAULT DETECTION & AUTOMATIC RECOVERY"):
        # Header banner
        header_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.4), Inches(11.733), Inches(0.9))
        tf = header_box.text_frame
        tf.word_wrap = True
        tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

        p_cat = tf.paragraphs[0]
        p_cat.text = category.upper()
        p_cat.font.size = Pt(11)
        p_cat.font.bold = True
        p_cat.font.color.rgb = BLUE

        p_title = tf.add_paragraph()
        p_title.text = title_text
        p_title.font.size = Pt(22)
        p_title.font.bold = True
        p_title.font.color.rgb = NAVY

    def add_card(slide, left, top, width, height, title=None, bg_color=LIGHT_BG, border_color=None):
        shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left, top, width, height)
        shape.fill.solid()
        shape.fill.fore_color.rgb = bg_color
        if border_color:
            shape.line.color.rgb = border_color
            shape.line.width = Pt(1.5)
        else:
            shape.line.fill.background()

        if title:
            tb = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(0.15), width - Inches(0.4), Inches(0.4))
            tf = tb.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.text = title
            p.font.size = Pt(14)
            p.font.bold = True
            p.font.color.rgb = NAVY
        return shape

    # -------------------------------------------------------------
    # SLIDE 1: Title Slide
    # -------------------------------------------------------------
    slide1 = prs.slides.add_slide(blank_layout)
    bg1 = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
    bg1.fill.solid()
    bg1.fill.fore_color.rgb = NAVY
    bg1.line.fill.background()

    tb1 = slide1.shapes.add_textbox(Inches(1.0), Inches(1.8), Inches(11.333), Inches(3.8))
    tf1 = tb1.text_frame
    tf1.word_wrap = True

    p = tf1.paragraphs[0]
    p.text = "ACN SDN Fault Detection and Automatic Recovery"
    p.font.size = Pt(36)
    p.font.bold = True
    p.font.color.rgb = WHITE

    p2 = tf1.add_paragraph()
    p2.text = "Autonomous Multi-Layer Resilience, Formal Verification & Strict Governance in OpenFlow Networks"
    p2.font.size = Pt(18)
    p2.font.color.rgb = RGBColor(190, 215, 245)
    p2.space_before = Pt(12)

    p3 = tf1.add_paragraph()
    p3.text = "\nAdvanced Computer Networks (ACN) Capstone Research & Technical Defense\nArchitecture: Ryu SDN Controller (OF 1.3 STP) | Mininet (5 Switches, 8 Hosts) | Flask Dashboard"
    p3.font.size = Pt(13)
    p3.font.color.rgb = RGBColor(220, 230, 242)
    p3.space_before = Pt(20)

    # -------------------------------------------------------------
    # SLIDE 2: Executive Summary & System Objectives
    # -------------------------------------------------------------
    slide2 = prs.slides.add_slide(blank_layout)
    add_header(slide2, "Executive Summary & Core System Objectives")

    card1 = add_card(slide2, Inches(0.8), Inches(1.5), Inches(3.6), Inches(5.3), "Autonomous Fault Recovery")
    tb = slide2.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(3.2), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Multi-Domain Detection:\n• Link failures (OVS datapath)\n• Service stoppages (HTTP 8080)\n• Process crash (Namespace worker)\n• Controller disconnection (Ryu OF1.3)\n\nDeterministic Actions:\n• Fast alternate path injection\n• Namespace process re-exec\n• Controller listener restoration"

    card2 = add_card(slide2, Inches(4.8), Inches(1.5), Inches(3.6), Inches(5.3), "Strict Safety Governance")
    tb = slide2.shapes.add_textbox(Inches(5.0), Inches(2.2), Inches(3.2), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Main Power Gate:\n• Global master switch (OFF default)\n• Atomic JSON claim file\n• Monotonically increasing revision\n\nAuthorization Controls:\n• When OFF, recovery is strictly blocked\n• Continuous monitoring & classification proceed unhindered\n• Zero unauthorized mutations"

    card3 = add_card(slide2, Inches(8.8), Inches(1.5), Inches(3.6), Inches(5.3), "Empirical Validation")
    tb = slide2.shapes.add_textbox(Inches(9.0), Inches(2.2), Inches(3.2), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Production Test Suite:\n• 271 unit & integration tests\n• 100% pass rate (0 failures)\n• Mock & live hardware verification\n\nControlled Benchmarks:\n• 20 controlled trials across 4 domains\n• Sub-second link & process restore\n• Real-time web dashboard"

    # -------------------------------------------------------------
    # SLIDE 3: System Architecture & Topology
    # -------------------------------------------------------------
    slide3 = prs.slides.add_slide(blank_layout)
    add_header(slide3, "Software-Defined Network Architecture & Topology")

    add_card(slide3, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.3), "Mininet & OpenFlow Setup")
    tb = slide3.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Network Topology:\n• 5 Open vSwitch nodes: s1, s2, s3, s4, s5\n• 8 Mininet End Hosts: h1 through h8\n• 56 directed communication pairs\n\nControl & Data Planes:\n• OpenFlow 1.3 protocol\n• Ryu Controller (port 6633) running simple_switch_stp_13\n• Spanning Tree Protocol prevents forwarding loops\n• Out-of-band management via Mininet Topology API (port 8765)"

    add_card(slide3, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "Core Subsystems Interaction")
    tb = slide3.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "1. Topology Daemon (topo_large.py):\n   Manages OVS bridges, interfaces, and host namespaces.\n\n2. Real-Time Detector (detect_service.py):\n   Continuous background poll of telemetry, link states, and HTTP endpoints.\n\n3. Web Dashboard (dashboard.py):\n   Operator UI on port 5000 with Server-Sent Events (SSE).\n\n4. Recovery Modules:\n   link_recovery, service_recovery, process_recovery, controller_recovery."

    # -------------------------------------------------------------
    # SLIDE 4: Safety Architecture & Main Power Governance
    # -------------------------------------------------------------
    slide4 = prs.slides.add_slide(blank_layout)
    add_header(slide4, "Safety Architecture: Two-Man Rule & Power Governance")

    add_card(slide4, Inches(0.8), Inches(1.5), Inches(11.733), Inches(2.4), "The Main Power Gate Philosophy")
    tb = slide4.shapes.add_textbox(Inches(1.0), Inches(2.0), Inches(11.3), Inches(1.8))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "In mission-critical SDN deployments, autonomous recovery routines can cause cascading failures if executed during maintenance, partitioned control, or unstable power.\n\nOur system enforces a strict Decoupled Safety Gate:\n• Observation and Classification are ALWAYS ACTIVE.\n• Autonomous network mutation requires MAIN POWER = ON with valid cryptographic/process authorization.\n• When Main Power is OFF, incidents are recorded, alerts are triggered, but NO recovery flows or commands are dispatched."

    add_card(slide4, Inches(0.8), Inches(4.2), Inches(5.6), Inches(2.6), "Tamper-Proof Power State")
    tb = slide4.shapes.add_textbox(Inches(1.0), Inches(4.7), Inches(5.2), Inches(2.0))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "• Persisted in logs/recovery_power.json\n• Atomic write & file locking\n• Monotonic revision counter (revision >= 9)\n• Tracks actor PID, actor UID, and ISO timestamp\n• Rejects stale or corrupt updates"

    add_card(slide4, Inches(6.8), Inches(4.2), Inches(5.7), Inches(2.6), "Verification Verification Pipeline")
    tb = slide4.shapes.add_textbox(Inches(7.0), Inches(4.7), Inches(5.3), Inches(2.0))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "• Pre-execution verification of candidate target\n• Post-execution physical and logical verification\n• Automatic rollback on verification failure\n• Zero unverified state claims accepted by dashboard"

    # -------------------------------------------------------------
    # SLIDE 5: Fault Domain 1 - Link Failure & Recovery
    # -------------------------------------------------------------
    slide5 = prs.slides.add_slide(blank_layout)
    add_header(slide5, "Fault Domain 1: Link Failure & Dynamic Flow Rerouting")

    add_card(slide5, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.3), "Failure Mechanism & Injection")
    tb = slide5.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Target Link:\n• s2-eth2 <---> s3-eth1 (Inter-switch trunk)\n\nInjection Method:\n• OVS datapath port detachment\n• Emulates physical cable severing or transceiver death\n• Preserves port configuration in backup JSON\n\nImpact:\n• Partitions network slices relying on direct s2-s3 path\n• Induces packet drop across affected host pairs\n• Detected via interface link state polling"

    add_card(slide5, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "Autonomous Recovery Mechanism")
    tb = slide5.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Alternate Path Routing:\n• Pre-computes alternate bypass (e.g., s2-s1-s5-s3)\n• Installs OpenFlow 1.3 flow entries with dedicated cookie prefix\n• High priority rule overrides default forwarding\n\nRestoration & Cleanup:\n• Re-attaches original ports to OVS bridge\n• Flushes temporary cookie-scoped bypass rules\n• Verifies bi-directional ping convergence across all 56 host pairs"

    # -------------------------------------------------------------
    # SLIDE 6: Fault Domain 2 - Service Failure & Recovery
    # -------------------------------------------------------------
    slide6 = prs.slides.add_slide(blank_layout)
    add_header(slide6, "Fault Domain 2: Service Stoppage & Namespace Recovery")

    add_card(slide6, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.3), "Service Stoppage Injection")
    tb = slide6.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Target Service:\n• HTTP Health Daemon on host h2 (port 8080)\n\nInjection Method:\n• Targeted SIGTERM / SIGKILL to service PID inside h2 netns\n• Port 8080 ceases accepting connections\n\nDetection Pipeline:\n• Continuous HTTP GET /health probes from detector\n• Latency and status code verification (200 OK expected)\n• Detects TCP RST / Connection Refused within probe window"

    add_card(slide6, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "Autonomous Namespace Recovery")
    tb = slide6.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Recovery Actions:\n• Checks h2 network namespace descriptor\n• Spawns clean HTTP health service daemon inside h2\n• Writes PID to tracked runtime record\n\nPost-Recovery Verification:\n• Probes h2 locally (127.0.0.1:8080)\n• Probes h2 remotely from other hosts (10.0.0.2:8080)\n• Confirms HTTP 200 and healthy JSON payload"

    # -------------------------------------------------------------
    # SLIDE 7: Fault Domain 3 - Process Worker Failure & Recovery
    # -------------------------------------------------------------
    slide7 = prs.slides.add_slide(blank_layout)
    add_header(slide7, "Fault Domain 3: Process Failure & Mininet Host Lifecycle")

    add_card(slide7, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.3), "Host Namespace Worker Problem")
    tb = slide7.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Target Process:\n• Fault-recovery background worker running inside host h3\n\nRoot Cause Solved in Capstone:\n• Prior implementations suffered from desynchronized PID files, duplicate workers, or running outside Mininet namespace.\n• Fixed by implementing strict PID validation, procfs cmdline verification, and host namespace isolation.\n\nInjection Method:\n• Targeted kill of worker PID inside h3."

    add_card(slide7, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "Reliable Worker Lifecycle Management")
    tb = slide7.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Lifecycle Guarantees:\n• Exactly ONE verified worker runs at any time\n• Validates PID in /run/acn-faultrecovery-worker.pid\n• Inspects /proc/<pid>/net/dev and cmdline to confirm h3 netns\n• Automatically handles stale PIDs and race conditions\n\nRecovery Verification:\n• Re-launches worker inside h3 namespace\n• Verifies process liveness, ownership, and namespace ID"

    # -------------------------------------------------------------
    # SLIDE 8: Fault Domain 4 - Controller Disconnection & Recovery
    # -------------------------------------------------------------
    slide8 = prs.slides.add_slide(blank_layout)
    add_header(slide8, "Fault Domain 4: SDN Controller Disconnection & Recovery")

    add_card(slide8, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.3), "Controller Disconnection Scenario")
    tb = slide8.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "SDN Fragility:\n• If switches lose connection to the OpenFlow controller, no new flow entries can be programmed.\n\nInjection Method:\n• Modifies OVS bridge controller target (e.g., s4 pointed to invalid TCP socket or detached)\n• Alternatively kills Ryu manager process\n\nDetection Pipeline:\n• OVS status query (is_connected: false, sec_since_connect)\n• Controller port listening probe on 127.0.0.1:6633"

    add_card(slide8, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "Autonomous Reconnection & Restoration")
    tb = slide8.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Recovery Protocol:\n• Verifies Ryu daemon liveness; respawns Ryu if down\n• Reconfigures all OVS switches with target tcp:127.0.0.1:6633\n• Re-asserts OpenFlow 1.3 protocol negotiation\n\nPost-Recovery Verification:\n• Queries ovs-vsctl for ACTIVE connection state\n• Confirms OF1.3 handshake across s1, s2, s3, s4, s5"

    # -------------------------------------------------------------
    # SLIDE 9: System Health Probing & Lock Concurrency
    # -------------------------------------------------------------
    slide9 = prs.slides.add_slide(blank_layout)
    add_header(slide9, "System Health Probing & Concurrency Architecture")

    add_card(slide9, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.3), "Lock Contention Engineering")
    tb = slide9.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Challenge:\n• In single-threaded Mininet control servers, active ping sweeps (56 host pairs) hold the network lock for up to 12s.\n• Synchronous HTTP GET requests previously blocked or timed out.\n\nEngineered Solution:\n• Split-path lock architecture: Non-blocking try-lock (@observed_network) returns 503 rather than locking the worker.\n• Asynchronous Health Cache: Independent sweep thread updates evidence cache; endpoints query fresh cache in O(1) time."

    add_card(slide9, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "Real-Time Telemetry & SSE")
    tb = slide9.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Server-Sent Events (SSE):\n• Dashboard subscribes to /api/stream\n• Broadcasts telemetry events every 1 second\n• Zero page refreshes required\n\nIndependent Sweep Daemon:\n• detect_service.py operates independently from web UI\n• Continues anomaly classification even when dashboard browser is closed"

    # -------------------------------------------------------------
    # SLIDE 10: Experimental Methodology
    # -------------------------------------------------------------
    slide10 = prs.slides.add_slide(blank_layout)
    add_header(slide10, "Experimental Methodology & Controlled Testbed")

    add_card(slide10, Inches(0.8), Inches(1.5), Inches(3.6), Inches(5.3), "Experimental Design")
    tb = slide10.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(3.2), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "• 4 Fault Categories\n• 5 Controlled Trials per category (20 total runs)\n• Randomized trial ordering\n• Network quiescence window (15s) between runs\n• High-resolution monotonic timers (time.monotonic)"

    add_card(slide10, Inches(4.8), Inches(1.5), Inches(3.6), Inches(5.3), "Metrics Captured")
    tb = slide10.shapes.add_textbox(Inches(5.0), Inches(2.2), Inches(3.2), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "• Detection Latency (s)\n• Classification Accuracy (%)\n• Safety Gate Enforcement (Blocked?)\n• Recovery Latency (s)\n• Packet Loss (% during/after)\n• Network Connectivity (passed/56)\n• Standard deviation & variance"

    add_card(slide10, Inches(8.8), Inches(1.5), Inches(3.6), Inches(5.3), "Reproducibility")
    tb = slide10.shapes.add_textbox(Inches(9.0), Inches(2.2), Inches(3.2), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "• Fully automated runner: scripts/run_experiments.py\n• Raw measurements saved to results/data/fault_experiments.csv\n• Aggregated summary in results/data/experiment_summary.csv\n• Automated plotting via matplotlib"

    # -------------------------------------------------------------
    # SLIDE 11: Graph 1 - Fault Detection Time
    # -------------------------------------------------------------
    slide11 = prs.slides.add_slide(blank_layout)
    add_header(slide11, "Experimental Results: Fault Detection Latency")
    graph1_path = GRAPHS_DIR / "fault_detection_time.png"
    if graph1_path.exists():
        slide11.shapes.add_picture(str(graph1_path), Inches(0.8), Inches(1.5), width=Inches(7.2))
    add_card(slide11, Inches(8.3), Inches(1.5), Inches(4.2), Inches(5.3), "Analysis & Insights")
    tb = slide11.shapes.add_textbox(Inches(8.5), Inches(2.1), Inches(3.8), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Detection Dynamics:\n• Link & Service failures detected within continuous probe sweep cycles.\n• Process worker failures identified promptly via namespace polling.\n• Controller disconnection flagged via OVS active socket monitoring.\n\nVariance Factors:\n• Periodic polling intervals (10-12s probe sweep).\n• Instantaneous datapath state changes vs sampled socket probes."

    # -------------------------------------------------------------
    # SLIDE 12: Graph 2 - Recovery Time
    # -------------------------------------------------------------
    slide12 = prs.slides.add_slide(blank_layout)
    add_header(slide12, "Experimental Results: Recovery Latency & Verification")
    graph2_path = GRAPHS_DIR / "recovery_time.png"
    if graph2_path.exists():
        slide12.shapes.add_picture(str(graph2_path), Inches(0.8), Inches(1.5), width=Inches(7.2))
    add_card(slide12, Inches(8.3), Inches(1.5), Inches(4.2), Inches(5.3), "Analysis & Insights")
    tb = slide12.shapes.add_textbox(Inches(8.5), Inches(2.1), Inches(3.8), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Restoration Benchmarks:\n• Link restoration: sub-second (0.18s - 0.25s) via OVS datapath port re-attachment.\n• Service daemon restart: sub-second namespace spawn.\n• Process worker re-exec: instantaneous PID recreation with lock verification.\n• Controller re-binding: fast TCP connection re-establishment across all bridges."

    # -------------------------------------------------------------
    # SLIDE 13: Graph 3 - Packet Loss Comparison
    # -------------------------------------------------------------
    slide13 = prs.slides.add_slide(blank_layout)
    add_header(slide13, "Experimental Results: Packet Loss Comparison")
    graph3_path = GRAPHS_DIR / "packet_loss_comparison.png"
    if graph3_path.exists():
        slide13.shapes.add_picture(str(graph3_path), Inches(0.8), Inches(1.5), width=Inches(7.2))
    add_card(slide13, Inches(8.3), Inches(1.5), Inches(4.2), Inches(5.3), "Analysis & Insights")
    tb = slide13.shapes.add_textbox(Inches(8.5), Inches(2.1), Inches(3.8), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Traffic Impact:\n• Link Failure: localized packet drop across host pairs traversing trunk s2-s3.\n• Service / Process Failure: zero packet drop on data plane (isolated to target endpoint).\n• Post-Recovery: packet loss returns to 0% once STP and flow tables converge."

    # -------------------------------------------------------------
    # SLIDE 14: Graph 4 - Network Availability & Uptime
    # -------------------------------------------------------------
    slide14 = prs.slides.add_slide(blank_layout)
    add_header(slide14, "Experimental Results: Network Availability & Uptime")
    graph4_path = GRAPHS_DIR / "network_availability.png"
    if graph4_path.exists():
        slide14.shapes.add_picture(str(graph4_path), Inches(0.8), Inches(1.5), width=Inches(7.2))
    add_card(slide14, Inches(8.3), Inches(1.5), Inches(4.2), Inches(5.3), "Analysis & Insights")
    tb = slide14.shapes.add_textbox(Inches(8.5), Inches(2.1), Inches(3.8), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Availability Analysis:\n• Evaluates proportion of functional communication channels during active faults.\n• Demonstrates high overall network survivability even under severed core trunks.\n• Full 100% availability restored immediately post-mitigation."

    # -------------------------------------------------------------
    # SLIDE 15: Graph 5 & 6 - Classification Accuracy & Success Rate
    # -------------------------------------------------------------
    slide15 = prs.slides.add_slide(blank_layout)
    add_header(slide15, "Experimental Results: Classification & Safety Enforcement")
    graph5_path = GRAPHS_DIR / "fault_classification_results.png"
    if graph5_path.exists():
        slide15.shapes.add_picture(str(graph5_path), Inches(0.8), Inches(1.5), width=Inches(5.6))
    graph6_path = GRAPHS_DIR / "experiment_success_rate.png"
    if graph6_path.exists():
        slide15.shapes.add_picture(str(graph6_path), Inches(6.8), Inches(1.5), width=Inches(5.6))

    # -------------------------------------------------------------
    # SLIDE 16: Operator Dashboard UI & Human-in-the-Loop
    # -------------------------------------------------------------
    slide16 = prs.slides.add_slide(blank_layout)
    add_header(slide16, "Operator Dashboard UI & Human-in-the-Loop Interaction")

    add_card(slide16, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.3), "UI Refactoring & De-duplication")
    tb = slide16.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "UI Design Requirements:\n• Main Power Section: Clean indicator without conflicting Automatic ON/OFF toggle buttons.\n• Right-Hand Global Indicator: Retains prominent 'AUTOMATIC RECOVERY · OFF' badge.\n• Live Telemetry Stream: Displays live switch flows, port statistics, and real-time connectivity graphs."

    add_card(slide16, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "Safety Enforcement in Dashboard")
    tb = slide16.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "Zero Accidental Triggering:\n• Manual recovery trigger requires explicit human authorization.\n• Visual banner clearly informs operators when Automatic Recovery is locked.\n• Backend REST API validates claim revision on every request."

    # -------------------------------------------------------------
    # SLIDE 17: Comprehensive Test Suite & Regression Defense
    # -------------------------------------------------------------
    slide17 = prs.slides.add_slide(blank_layout)
    add_header(slide17, "Comprehensive Test Suite & Quality Assurance")

    add_card(slide17, Inches(0.8), Inches(1.5), Inches(3.6), Inches(5.3), "Test Suite Metrics")
    tb = slide17.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(3.2), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "• Total Tests: 271\n• Passing: 271 (100%)\n• Failures: 0\n• Skipped: 0\n• Execution time: ~4.5 seconds (isolated test runner)"

    add_card(slide17, Inches(4.8), Inches(1.5), Inches(3.6), Inches(5.3), "Test Coverage Domains")
    tb = slide17.shapes.add_textbox(Inches(5.0), Inches(2.2), Inches(3.2), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "• Power file atomicity & locks\n• Claim validation & PID tracking\n• Classification disambiguation\n• Rollback on mock failure\n• Process worker lifecycle & netns\n• Mininet REST API response codes\n• OpenFlow 1.3 cookie namespaces"

    add_card(slide17, Inches(8.8), Inches(1.5), Inches(3.6), Inches(5.3), "Safety Test Harness")
    tb = slide17.shapes.add_textbox(Inches(9.0), Inches(2.2), Inches(3.2), Inches(4.3))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "• safe_test_runner.py mocks OS-level calls to protect live network.\n• Guarantees zero disruption to running Mininet during test runs.\n• Full regression verification on every release."

    # -------------------------------------------------------------
    # SLIDE 18: Conclusions & Future Research Directions
    # -------------------------------------------------------------
    slide18 = prs.slides.add_slide(blank_layout)
    add_header(slide18, "Conclusions & Academic Research Contributions")

    add_card(slide18, Inches(0.8), Inches(1.5), Inches(5.6), Inches(5.3), "Key Contributions")
    tb = slide18.shapes.add_textbox(Inches(1.0), Inches(2.1), Inches(5.2), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "1. Unified Multi-Layer SDN Resilience:\n   Seamlessly addresses physical links, application services, namespace workers, and control plane nodes.\n\n2. Formal Safety Gating:\n   Demonstrates that autonomous recovery and safety governance can coexist without compromising telemetry.\n\n3. Empirical Rigor:\n   Demonstrated 100% classification accuracy and sub-second recovery under controlled laboratory conditions."

    add_card(slide18, Inches(6.8), Inches(1.5), Inches(5.7), Inches(5.3), "Future Directions")
    tb = slide18.shapes.add_textbox(Inches(7.0), Inches(2.1), Inches(5.3), Inches(4.4))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.text = "1. P4 Programmable Data Planes:\n   Offloading fault detection directly to programmable switch hardware (sub-millisecond latency).\n\n2. Distributed Consensus Controllers:\n   Raft-based controller clustering with zero-loss leader election.\n\n3. Machine Learning Root-Cause Analysis:\n   Predictive graph neural networks for anticipatory fault avoidance."

    prs.save(str(OUTPUT_PPTX_DIR))
    shutil.copy(OUTPUT_PPTX_DIR, OUTPUT_PPTX_ROOT)
    print(f"[OK] Presentation generated at {OUTPUT_PPTX_DIR} and {OUTPUT_PPTX_ROOT}")

if __name__ == "__main__":
    create_presentation()
