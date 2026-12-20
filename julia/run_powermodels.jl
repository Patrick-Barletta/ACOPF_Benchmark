# Reference arm: PowerModels.jl + Ipopt, the formulation and solver most readers know.
# It is a third implementation of the model contract and anchors the objective values.
#
#   julia --project=julia/env_pm julia/run_powermodels.jl --instances instances --out results \
#         --case ACTIVSg200 --workload W1 [--tol 1e-8] [--linear-solver ma27] [--repeat 0] \
#         [--shard 0 --nshards 8 --barrier results/barrier_x]
#
# NOT executed by its author. Run the smoke test in README.md before trusting a number.

import Pkg
using PowerModels, Ipopt, JuMP
include(joinpath(@__DIR__, "common.jl"))
PowerModels.silence()

function main()
    opt = parse_cli(ARGS)
    dir = opt["instances"]; outdir = getopt(opt, "out", "results"); case = opt["case"]; workload = opt["workload"]
    tol = getnum(opt, "tol", 1e-8); linsol = getopt(opt, "linear-solver", "default")
    repeat_id = getint(opt, "repeat", 0); shard = getint(opt, "shard", 0); nshards = getint(opt, "nshards", 1)
    manifest = load_manifest(dir)
    insts = select_instances(manifest; case, workload, limit = getint(opt, "limit", 0), shard, nshards)
    isempty(insts) && error("no instances for $case $workload")
    attrs = Any["tol" => tol, "print_level" => 0, "max_wall_time" => getnum(opt, "max-wall", 900.0)]
    linsol != "default" && push!(attrs, "linear_solver" => linsol)
    optimizer = optimizer_with_attributes(Ipopt.Optimizer, attrs...)
    variant = join(filter(!isempty, [linsol == "default" ? "" : linsol, @sprintf("tol%.0e", tol)]), "-")
    tag = "powermodels_ipopt__$(variant)__$(case)__$(workload)__r$(repeat_id)" * (nshards > 1 ? "__s$(shard)of$(nshards)" : "")
    rf = open_results(outdir, tag, Dict{String,Any}(
        "arm" => "powermodels_ipopt", "variant" => variant, "mode" => nshards > 1 ? "parallel" : "sequential",
        "case" => case, "workload" => workload, "repeat" => repeat_id, "precision" => "FP64", "start" => "cold",
        "solver_tol" => tol, "shard" => shard, "nshards" => nshards, "suite" => manifest["suite"]["name"],
        "env" => env_info(instances_dir = dir)))

    function solve_instance(path)
        t0 = time_ns()
        data = PowerModels.parse_file(path)
        t1 = time_ns()
        result = PowerModels.solve_ac_opf(data, optimizer)
        t2 = time_ns()
        ids = read_bus_ids(path)
        sol = get(result, "solution", Dict())
        bus = get(sol, "bus", Dict()); gen = get(sol, "gen", Dict())
        vm = [Float64(get(get(bus, string(i), Dict()), "vm", NaN)) for i in ids]
        va = [Float64(get(get(bus, string(i), Dict()), "va", NaN)) for i in ids]
        ng = length(data["gen"])
        pg = [Float64(get(get(gen, string(g), Dict()), "pg", NaN)) for g in 1:ng]
        qg = [Float64(get(get(gen, string(g), Dict()), "qg", NaN)) for g in 1:ng]
        t3 = time_ns()
        status = string(result["termination_status"])
        rec = Dict{String,Any}("status" => status, "reported_success" => status == "LOCALLY_SOLVED",
                               "objective" => Float64(get(result, "objective", NaN)), "iterations" => nothing,
                               "t_setup" => (t1 - t0) / 1e9, "t_solve" => (t2 - t1) / 1e9, "t_extract" => (t3 - t2) / 1e9,
                               "t_solver_reported" => Dict("total" => get(result, "solve_time", NaN)), "batch_id" => nothing)
        return rec, vm, va, pg, qg
    end

    first_path = check_hash(dir, insts[1])
    tw = time_ns(); solve_instance(first_path); t_warmup = (time_ns() - tw) / 1e9
    barrier(getopt(opt, "barrier", ""), shard)
    t_first = time(); t_run = time_ns()
    for inst in insts
        path = check_hash(dir, inst)
        rec, vm, va, pg, qg = solve_instance(path)
        rel = solution_relpath(rf, tag, inst["id"])
        write_solution(joinpath(outdir, rel), inst["id"], vm, va, pg, qg)
        rec["record"] = "solve"; rec["instance"] = inst["id"]; rec["solution_file"] = replace(rel, "\\" => "/")
        emit(rf, rec)
        @printf("powermodels_ipopt  %-28s %-18s obj %.6e  solve %.3fs\n", inst["id"], rec["status"], rec["objective"], rec["t_solve"])
    end
    emit(rf, Dict{String,Any}("record" => "footer", "t_run_wall" => (time_ns() - t_run) / 1e9, "t_warmup" => t_warmup,
                              "n" => length(insts), "t_first_start_epoch" => t_first, "t_last_end_epoch" => time()))
    close(rf.io)
end

main()
