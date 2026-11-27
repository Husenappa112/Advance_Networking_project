"""Dijkstra-based dynamic alternative path computation and OpenFlow flow generator.

Implements real SDN rerouting for arbitrary single/multiple link failures and
switch failures across the OpenFlow network. Avoids failed edges and nodes,
prevents routing loops, and computes optimal alternative paths.
"""

from collections import deque
import heapq
import hashlib
import ipaddress
import re
import subprocess
import time

COOKIE_PREFIX = 0xAC4E000000000000
COOKIE_MASK = 0xFFFF000000000000
PRIORITY = 41000


def dijkstra_shortest_path(graph, source, target, weights=None):
    """Compute optimal shortest path using Dijkstra's algorithm.

    graph: dict mapping node -> dict of peer -> interface/weight
    source: start node name
    target: destination node name
    weights: optional dict of (u, v) -> cost
    """
    if source not in graph or target not in graph:
        return None
    if source == target:
        return [source]

    distances = {node: float("inf") for node in graph}
    distances[source] = 0
    previous = {}
    pq = [(0, source)]

    while pq:
        dist, current = heapq.heappop(pq)
        if dist > distances[current]:
            continue
        if current == target:
            break

        for neighbor in sorted(graph.get(current, {})):
            edge_cost = 1
            if weights and (current, neighbor) in weights:
                edge_cost = weights[(current, neighbor)]
            elif weights and (neighbor, current) in weights:
                edge_cost = weights[(neighbor, current)]

            new_dist = dist + edge_cost
            if new_dist < distances[neighbor]:
                distances[neighbor] = new_dist
                previous[neighbor] = current
                heapq.heappush(pq, (new_dist, neighbor))

    if target not in previous and source != target:
        return None

    path = []
    curr = target
    while curr in previous:
        path.append(curr)
        curr = previous[curr]
    path.append(source)
    path.reverse()
    return path


def filter_topology(graph, hosts, failed_edges=None, failed_nodes=None):
    """Return active subgraph excluding failed edges and failed nodes."""
    failed_edges = {frozenset(edge) for edge in (failed_edges or [])}
    failed_nodes = set(failed_nodes or [])

    active_graph = {}
    for node, peers in graph.items():
        if node in failed_nodes:
            continue
        active_graph[node] = {}
        for peer, intf in peers.items():
            if peer in failed_nodes:
                continue
            if frozenset((node, peer)) in failed_edges:
                continue
            active_graph[node][peer] = intf

    active_hosts = {}
    isolated_hosts = {}
    for host_name, hdata in hosts.items():
        sw = hdata.get("switch")
        if sw in failed_nodes:
            isolated_hosts[host_name] = "Switch %s is down" % sw
        elif not hdata.get("up", True):
            isolated_hosts[host_name] = "Host port is down"
        else:
            active_hosts[host_name] = hdata

    return active_graph, active_hosts, isolated_hosts


def analyze_failure_impact(graph, hosts, failed_edges=None, failed_nodes=None):
    """Perform root-cause analysis and impact assessment on network reachability."""
    active_graph, active_hosts, isolated_hosts = filter_topology(
        graph, hosts, failed_edges=failed_edges, failed_nodes=failed_nodes
    )

    affected_host_pairs = []
    surviving_host_pairs = []
    unreachable_host_pairs = []

    all_host_names = sorted(hosts.keys())
    for i, src in enumerate(all_host_names):
        for dst in all_host_names:
            if src == dst:
                continue
            pair = (src, dst)
            if src in isolated_hosts or dst in isolated_hosts:
                unreachable_host_pairs.append(pair)
                continue

            src_sw = hosts[src]["switch"]
            dst_sw = hosts[dst]["switch"]

            path = dijkstra_shortest_path(active_graph, src_sw, dst_sw)
            if path is not None:
                surviving_host_pairs.append(pair)
                # Check if original primary path was affected
                orig_path = dijkstra_shortest_path(graph, src_sw, dst_sw)
                failed_set = {frozenset(e) for e in (failed_edges or [])}
                was_affected = False
                if orig_path:
                    for u, v in zip(orig_path, orig_path[1:]):
                        if frozenset((u, v)) in failed_set or u in (failed_nodes or []) or v in (failed_nodes or []):
                            was_affected = True
                            break
                if was_affected:
                    affected_host_pairs.append(pair)
            else:
                unreachable_host_pairs.append(pair)

    return {
        "active_switches": sorted(active_graph.keys()),
        "failed_switches": sorted(failed_nodes or []),
        "failed_links": [list(e) for e in (failed_edges or [])],
        "active_hosts": sorted(active_hosts.keys()),
        "isolated_hosts": isolated_hosts,
        "affected_host_pairs": affected_host_pairs,
        "surviving_host_pairs": surviving_host_pairs,
        "unreachable_host_pairs": unreachable_host_pairs,
        "is_fully_recoverable": len(unreachable_host_pairs) == 0,
        "is_partially_recoverable": len(surviving_host_pairs) > 0 and len(unreachable_host_pairs) > 0,
        "is_unrecoverable": len(surviving_host_pairs) == 0,
    }


def compute_recovery_flow_rules(active_graph, active_hosts, cookie, priority=PRIORITY, get_ofport=None):
    """Compute OpenFlow 1.3 rules to route between all active hosts across active_graph."""
    flows = {sw: [] for sw in active_graph}
    forwarding_table = {}

    for dst_name, dst_data in sorted(active_hosts.items()):
        dst_ip = str(ipaddress.IPv4Address(dst_data["host"].IP()))
        dst_sw = dst_data["switch"]

        for sw in sorted(active_graph):
            path = dijkstra_shortest_path(active_graph, sw, dst_sw)
            if path is None:
                continue

            if len(path) == 1:
                # Target host is directly connected to this switch
                intf = dst_data["interface"]
            else:
                next_hop = path[1]
                intf = active_graph[sw][next_hop]

            name = getattr(intf, "name", str(intf))
            port = None
            if get_ofport:
                port = get_ofport(name)
            else:
                # Default parse from interface name or ovs-vsctl
                match = re.search(r"-eth(\d+)", name)
                if match:
                    port = int(match.group(1))

            if port is None or port <= 0:
                raise RuntimeError("Could not resolve OpenFlow port for interface: %s" % name)

            forwarding_table["%s:%s" % (sw, dst_name)] = {
                "path": path,
                "interface": name,
                "ofport": port,
            }

            prefix = "cookie=%s,table=0,priority=%s,idle_timeout=0,hard_timeout=0," % (hex(cookie), priority)
            flows[sw].append(prefix + "ip,nw_dst=%s,actions=output:%s" % (dst_ip, port))
            flows[sw].append(prefix + "arp,arp_tpa=%s,actions=output:%s" % (dst_ip, port))

    return flows, forwarding_table
