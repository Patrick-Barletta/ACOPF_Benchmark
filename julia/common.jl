# Shared by the Julia runners: command line, manifest, result records, environment.
# Written against ExaModels 0.15.0, ExaModelsPower 0.4.8, MadNLP / CuMadNLP 0.12.1.
# NOT executed by its author (no Julia or GPU was available): run the smoke test first.

using JSON, SHA, Dates, Printf

function parse_cli(args)
    opt = Dict{String,String}()
    i = 1
    while i <= length(args)
        a = args[i]
        startswith(a, "--") || error("unexpected argument $a")
        if i < length(args) && !startswith(args[i+1], "--")
            opt[a[3:end]] = args[i+1]; i += 2
        else
            opt[a[3:end]] = "true"; i += 1
        end
    end
    return opt
end

getopt(opt, key, default) = get(opt, key, default)
getnum(opt, key, default) = haskey(opt, key) ? parse(Float64, opt[key]) : Float64(default)
getint(opt, key, default) = haskey(opt, key) ? parse(Int, opt[key]) : Int(default)

load_manifest(dir) = JSON.parsefile(joinpath(dir, "manifest.json"))

"Instances of one case and workload, in manifest order, optionally one shard of them."
function select_instances(manifest; case, workload, limit = 0, shard = 0, nshards = 1)
    xs = [i for i in manifest["instances"] if i["case"] == case && i["workload"] == workload]
    limit > 0 && (xs = xs[1:min(limit, length(xs))])
    return [x for (k, x) in enumerate(xs) if (k - 1) % nshards == shard]
end

function check_hash(dir, inst)
    path = joinpath(dir, inst["file"])
    got = bytes2hex(open(sha256, path))
    got == inst["sha256"] || error("$(inst["id"]): file hash does not match the manifest")
    return path
end

"Bus numbers of a canonical file, in file order (used once per run to check parser order)."
function read_bus_ids(path)
    ids = Int[]
    inbus = false
    for line in eachline(path)
        if startswith(line, "mpc.bus = [")
            inbus = true
        elseif inbus && startswith(line, "];")
            break
        elseif inbus
            s = strip(line)
            (isempty(s) || startswith(s, "%")) && continue
            push!(ids, parse(Int, first(split(s))))
        end
    end
    return ids
end

function write_solution(path, id, vm, va, pg, qg)
    mkpath(dirname(path))
    open(path, "w") do io
        JSON.print(io, Dict("schema" => "acopf-solution-v1", "instance" => id,
                            "vm" => collect(Float64, vm), "va" => collect(Float64, va),
                            "pg" => collect(Float64, pg), "qg" => collect(Float64, qg)))
    end
end

function package_versions(names)
    out = Dict{String,String}()
    try
        deps = Base.invokelatest(getfield(Main, :Pkg).dependencies)
        for (_, d) in deps
            d.name in names && (out[d.name] = string(d.version))
        end
    catch
    end
    return out
end

function file_sha256(path)
    isfile(path) ? bytes2hex(open(sha256, path)) : ""
end

function git_head_commit()
    try
        dir = @__DIR__
        h = strip(read(`git -C $dir rev-parse HEAD`, String))
        dirty = !isempty(strip(read(`git -C $dir status --porcelain --untracked-files=no`, String)))
        return dirty ? (h * "-dirty") : h
    catch
        return "unknown"
    end
end

function active_manifest_sha256()
    try
        proj = Base.active_project()
        proj === nothing && return ""
        return file_sha256(joinpath(dirname(proj), "Manifest.toml"))
    catch
        return ""
    end
end

function env_info(; gpu = "", instances_dir = "", cuda_runtime = "", cuda_driver = "", cudss = "")
    cpu = try Sys.cpu_info()[1].model catch; "unknown" end
    d = Dict{String,Any}(
        "julia" => string(VERSION), "cpu" => cpu, "cpu_threads" => Sys.CPU_THREADS,
        "julia_threads" => Threads.nthreads(), "os" => string(Sys.KERNEL, " ", Sys.MACHINE),
        "gpu" => gpu, "started_utc" => string(now(UTC)),
        "git_commit" => git_head_commit(),
        "julia_manifest_sha256" => active_manifest_sha256(),
        "instances_manifest_sha256" => isempty(instances_dir) ? "" : file_sha256(joinpath(instances_dir, "manifest.json")),
        "packages" => package_versions(["ExaModels", "ExaModelsPower", "MadNLP", "CuMadNLP", "CUDA",
                                        "NLPModelsIpopt", "Ipopt", "PowerModels", "JuMP", "CUDSS", "HSL"]))
    !isempty(cuda_runtime) && (d["cuda_runtime"] = cuda_runtime)
    !isempty(cuda_driver) && (d["cuda_driver"] = cuda_driver)
    !isempty(cudss) && (d["cudss"] = cudss)
    return d
end

mutable struct ResultFile
    io::IO
    dir::String
    arm::String
end

function open_results(outdir, name, header::Dict)
    mkpath(outdir)
    io = open(joinpath(outdir, name * ".jsonl"), "w")
    header["record"] = "header"; header["schema"] = "acopf-result-v1"
    println(io, JSON.json(header)); flush(io)
    return ResultFile(io, outdir, header["arm"])
end

function emit(rf::ResultFile, rec::Dict)
    println(rf.io, JSON.json(rec)); flush(rf.io)
end

solution_relpath(rf::ResultFile, tag, id) = joinpath("solutions", tag, id * ".json")

"Wait at a start line shared by several processes (see scripts/run_parallel.sh)."
function barrier(dir, shard)
    isempty(dir) && return
    mkpath(dir)
    touch(joinpath(dir, "ready_$shard"))
    while !isfile(joinpath(dir, "go"))
        sleep(0.05)
    end
end
