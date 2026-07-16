# Rust Core Scalability Plan (Revised)

## Architecture Constraints

**Hard Constraints**:
- `#![no_std]` - No standard library, no threads, no dynamic allocation
- `#![forbid(unsafe_code)]` - No unsafe operations allowed
- All types are fixed-size and stack-allocated

**Implications**:
- No `Vec`, `Cow`, `SmallVec`, or allocator work in core
- No `MaybeUninit`, custom allocators, or unsafe-adjacent pooling
- No `rayon`, `crossbeam`, or thread pools in core
- No async I/O in core

**Where Optimizations Belong**:
- **Core (`inkreceipts-core`)**: Small, auditable, constant-shape crypto/policy kernel
- **Host (`inkreceipts-host`)**: `std`-based, where allocation, threads, and I/O actually happen

## Realistic Optimization Targets

### 1. Batch Verification (Host-Side)
**When needed**: Long-running processes that verify many receipts (audits, CI gates, bulk imports)
**Implementation**: `std::thread::scope` for parallel verification
**Benchmark**: Compare sequential vs. parallel at realistic batch sizes

### 2. Hash Memoization (Host-Side)
**When needed**: Long-lived processes re-hashing same policy/manifest repeatedly
**Implementation**: `HashMap`-based cache with proper invalidation
**Benchmark**: Measure cache hit rates and performance impact

### 3. PolicyFacts - No Optimization Needed
- Already 8 fields, `Copy`, efficient
- Multi-variant enums don't map to bitflags
- Refactoring would be lateral rewrite, not optimization

### 4. Parallel Hashing - Not Applicable
- Core hashes small, fixed-size payloads
- Parallelization pays off for large inputs, not small TLVs
- Parallelism happens at receipt level, not hash level

## Revised Implementation Roadmap

### Phase 0: Establish Baseline (Host-Only)
```rust
// Add to inkreceipts-host/Cargo.toml
[dev-dependencies]
criterion = "0.5"
```

**Benchmarks to add**:
- Single `verify()` call
- Single `gate()` call  
- Batch verification (once batch size is known)

### Phase 1: Batch Verification (Host-Only)
```rust
pub fn verify_many(
    receipt_paths: &[PathBuf],
    manifest_path: &str,
) -> Vec<(PathBuf, Result<VerifiedReceiptSummary, HostError>)> {
    // Use std::thread::scope for parallel verification
    // Preserve input order in output
    // Bound thread count for large batches
}
```

### Phase 2: Hash Memoization (Host-Only)
```rust
pub struct HashCache {
    policy_cache: HashMap<PolicyHash, Sha256Digest>,
    manifest_cache: HashMap<ManifestHash, Sha256Digest>,
}

impl HashCache {
    pub fn new() -> Self { /* ... */ }
    pub fn get_policy_hash(&mut self, policy: &Policy) -> Sha256Digest {
        /* ... */
    }
}
```

### Phase 3: Re-benchmark
- Only proceed if Phase 0 shows bottlenecks
- Don't optimize without measured reasons

## Explicitly Not Doing (and Why)

| Original Proposal | Status | Reason |
|---|---|---|
| `MaybeUninit` in `ModelWaist` | ❌ | Requires `unsafe` |
| Custom allocators in core | ❌ | Core has no `alloc` dependency |
| `Cow`/`SmallVec` in core | ❌ | Nothing to optimize - already no heap allocation |
| `rayon`/`crossbeam` in core | ❌ | `no_std` has no thread support |
| `Arc<Mutex<...>>` in core | ❌ | No shared mutable state exists |
| Async I/O in core | ❌ | No I/O happens in core |
| Bitflags for `PolicyFacts` | ❌ | Doesn't fit - multi-variant enums |

## Next Steps

1. **Add baseline benchmarks** to host crate
2. **Establish throughput targets** from real workloads
3. **Implement batch verification** if needed
4. **Add hash memoization** if repeated hashing is observed
5. **Re-benchmark** before any further changes

**Key Principle**: Don't optimize without measured reasons. Every change needs a before/after benchmark showing actual improvement.