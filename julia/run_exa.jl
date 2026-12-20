# One instance at a time through an ExaModelsPower model:
#   ipopt_exa    Ipopt (NLPModelsIpopt) on the CPU model
#   madnlp_cpu   MadNLP on the CPU model
#   madnlp_gpu   MadNLP (CuMadNLP, cuDSS) on the CUDA model
#
#   julia --project=julia/env julia/run_exa.jl --instances instances --out results \
#         --case ACTIVSg200 --workload W2 --arm madnlp_gpu [--preset condensed] [--tol 1e-8] \
#         [--repeat 0] [--limit 8] [--start cold|base] [--linear-solver ma27] \
#         [--shard 0 --nshards 8 --barrier results/barrier_x]
#
# NOT executed by its author. Run the smoke test in README.md before trusting a number.

const OPT = let o = Dict{String,String}(); i = 1
    while i <= length(ARGS)
        if i < length(ARGS) && !startswith(ARGS[i+1], "--"); o[ARGS[i][3:end]] = ARGS[i+1]; i += 2
        else o[ARGS[i][3:end]] = "true"; i += 1 end
    end; o end
const ARM = get(OPT, "arm", "madnlp_gpu")
const GPU = ARM == "madnlp_gpu"

import Pkg
using ExaModels, ExaModelsPower
if GPU
    using CUDA, CuMadNLP
    const MAD = CuMadNLP.MadNLPCore
elseif ARM == "madnlp_cpu"
    using MadNLP
    const MAD = MadNLP.MadNLPCore
elseif ARM == "ipopt_exa"
    using NLPModelsIpopt
else
    error("unknown --arm $ARM (ipopt_exa, madnlp_cpu, madnlp_gpu)")
end
include(joinpath(@__DIR__, "common.jl"))

const TOL = getnum(OPT, "tol", 1e-8)
const PRESET = getopt(OPT, "preset", "default")
const LINSOL = getopt(OPT, "linear-solver", "default")
const MAXWALL = getnum(OPT, "max-wall", 900.0)
const START = getopt(OPT, "start", "cold")

function solver_kwargs()
    if ARM == "ipopt_exa"
        kw = Dict{Symbol,Any}(:tol => TOL, :print_level => 0, :max_wall_time => MAXWALL)
        LINSOL != "default" && (kw[:linear_solver] = LINSOL)          # e.g. ma27 with HSL installed
        return kw
    end
    kw = Dict{Symbol,Any}(:tol => TOL, :print_level => MAD.ERROR, :max_wall_time => MAXWALL)
    if PRESET == "condensed"
        kw[:preset] = MAD.CondensedPreset
    elseif PRESET == "shifted"
        kw[:preset] = MAD.ShiftedPreset
    elseif PRESET == "augmented"
        kw[:preset] = MAD.AugmentedPreset
    elseif PRESET != "default"
        error("unknown --preset $PRESET")
    end
    if LINSOL == "ma27"
        kw[:linear_solver] = MAD.Ma27Solver
    elseif LINSOL == "ma57"
        kw[:linear_solver] = MAD.Ma57Solver
    elseif LINSOL != "default"
        error("unknown --linear-solver $LINSOL for MadNLP (ma27, ma57)")
    end
    return kw
end

run_solver(model, kw) = ARM == "ipopt_exa" ? ipopt(model; kw...) : madnlp(model; kw...)

function status_of(result)
    s = string(result.status)
    ok = ARM == "ipopt_exa" ? (result.status == :first_order) : (result.status == MAD.SOLVE_SUCCEEDED)
    return s, ok
end

function solver_times(result)
    if ARM == "ipopt_exa"
        return Dict("total" => result.elapsed_time)
    end
    c = result.counters
    return Dict("total" => c.total_time, "linear_solver" => c.linear_solver_time,
                "factorization" => c.factorization_time, "symbolic" => c.symbolic_time,
                "eval" => c.eval_function_time)
end

"Build, solve and unpack one instance. Returns the record fields and the four solution arrays."
function solve_instance(path, kw; start = (;))
    backend = GPU ? CUDABackend() : nothing
    t0 = time_ns()
    model, vars, cons = ac_opf_model(path; backend = backend, form = Polar(), T = Float64, start = start)
    GPU && CUDA.synchronize()
    t1 = time_ns()
    result = run_solver(model, kw)
    GPU && CUDA.synchronize()
    t2 = time_ns()
    vm = vec(Array(solution(result, vars.vm))); va = vec(Array(solution(result, vars.va)))
    pg = vec(Array(solution(result, vars.pg))); qg = vec(Array(solution(result, vars.qg)))
    t3 = time_ns()
    s, ok = status_of(result)
    rec = Dict{String,Any}("status" => s, "reported_success" => ok, "objective" => Float64(result.objective),
                           "iterations" => result.iter, "t_setup" => (t1 - t0) / 1e9, "t_solve" => (t2 - t1) / 1e9,
                           "t_extract" => (t3 - t2) / 1e9, "t_solver_reported" => solver_times(result),
                           "batch_id" => nothing)
    return rec, vm, va, pg, qg
end

function main()
    dir = OPT["instances"]; outdir = getopt(OPT, "out", "results")
    case = OPT["case"]; workload = OPT["workload"]
    repeat_id = getint(OPT, "repeat", 0); shard = getint(OPT, "shard", 0); nshards = getint(OPT, "nshards", 1)
    manifest = load_manifest(dir)
    insts = select_instances(manifest; case, workload, limit = getint(OPT, "limit", 0), shard, nshards)
    isempty(insts) && error("no instances for $case $workload")
    kw = solver_kwargs()
    variant = join(filter(!isempty, [PRESET == "default" ? "" : PRESET, LINSOL == "default" ? "" : LINSOL,
                                     @sprintf("tol%.0e", TOL)]), "-")
    tag = "$(ARM)__$(variant)__$(case)__$(workload)__r$(repeat_id)" * (nshards > 1 ? "__s$(shard)of$(nshards)" : "")
    gpu_name = GPU ? CUDA.name(CUDA.device()) : ""
    cuda_rt = GPU ? string(CUDA.runtime_version()) : ""
    cuda_drv = GPU ? string(CUDA.driver_version()) : ""
    cudss_v = GPU ? string(CuMadNLP.CUDSS.version()) : ""
    rf = open_results(outdir, tag, Dict{String,Any}(
        "arm" => ARM, "variant" => variant, "mode" => nshards > 1 ? "parallel" : "sequential",
        "case" => case, "workload" => workload, "repeat" => repeat_id, "precision" => "FP64",
        "start" => START, "solver_tol" => TOL, "shard" => shard, "nshards" => nshards,
        "options" => Dict(string(k) => string(v) for (k, v) in kw), "suite" => manifest["suite"]["name"],
        "env" => env_info(gpu = gpu_name, instances_dir = dir, cuda_runtime = cuda_rt,
                          cuda_driver = cuda_drv, cudss = cudss_v)))

    # warm start from this arm's own base-case solution, if asked for (reported in a separate table)
    start = (;)
    if START == "base"
        base = JSON.parsefile(joinpath(outdir, "solutions", "$(ARM)__$(variant)__$(case)__W1__r0", "$(case)__W1__base.json"))
        workload == "W3" && error("--start base is defined for W2 only: W3 changes the branch set")
        start = (vm = Float64.(base["vm"]), va = Float64.(base["va"]), pg = Float64.(base["pg"]), qg = Float64.(base["qg"]))
    end

    # one uncounted solve: compilation, GPU and linear-solver initialization
    first_path = check_hash(dir, insts[1])
    ids = read_bus_ids(first_path)
    try
        parsed = ExaModelsPower.parse_ac_power_data(first_path, Float64)
        [b.bus_i for b in parsed.bus] == ids || error("parser bus order differs from the file order")
    catch e
        e isa ErrorException && occursin("bus order", e.msg) && rethrow()
        # MadNLP exports its own @warn, so plain printing is used here
        println(stderr, "warning: could not check the parser's bus order (", e, "); the verifier will still catch a mismatch")
    end
    tw = time_ns(); solve_instance(first_path, kw; start); t_warmup = (time_ns() - tw) / 1e9

    barrier(getopt(OPT, "barrier", ""), shard)
    t_first = time(); t_run = time_ns()
    for (k, inst) in enumerate(insts)
        path = check_hash(dir, inst)
        rec, vm, va, pg, qg = solve_instance(path, kw; start)
        rel = solution_relpath(rf, tag, inst["id"])
        write_solution(joinpath(outdir, rel), inst["id"], vm, va, pg, qg)
        rec["record"] = "solve"; rec["instance"] = inst["id"]; rec["solution_file"] = replace(rel, "\\" => "/")
        emit(rf, rec)
        GC.gc(false)
        GPU && k % 8 == 0 && CUDA.reclaim()
        @printf("%s  %-28s %-24s obj %.6e  it %4d  setup %.3fs  solve %.3fs\n", ARM, inst["id"], rec["status"],
                rec["objective"], rec["iterations"], rec["t_setup"], rec["t_solve"])
    end
    emit(rf, Dict{String,Any}("record" => "footer", "t_run_wall" => (time_ns() - t_run) / 1e9, "t_warmup" => t_warmup,
                              "n" => length(insts), "t_first_start_epoch" => t_first, "t_last_end_epoch" => time()))
    close(rf.io)
end

main()
