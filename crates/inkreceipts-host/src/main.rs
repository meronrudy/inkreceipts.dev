// Add benchmarking code to host crate

use criterion::{black_box, criterion_group, criterion_main, Criterion};
use inkreceipts_host::{verify, gate};

fn bench_verify(c: &mut Criterion) {
    let receipt = inkreceipts_host::verify_input_json("{\"action\":\"test\"}")?;
    c.bench_function("verify", |b| b.iter(|| black_box(verify(&receipt))));
}

fn bench_gate(c: &mut Criterion) {
    let input = inkreceipts_host::gate_input_json("{\"action\":\"test\"}")?;
    c.bench_function("gate", |b| b.iter(|| black_box(gate(input))));
}

fn bench_batch_verify(c: &mut Criterion) {
    let receipts = vec![
        inkreceipts_host::verify_input_json("{\"action\":\"test1\"}")?.into(),
        inkreceipts_host::verify_input_json("{\"action\":\"test2\"}")?.into(),
    ];
    c.bench_function("batch_verify", |b| {
        b.iter(|| {
            let mut results = vec![];
            for receipt in &receipts {
                results.push(black_box(verify(receipt)));
            }
            results
        })
    });
}

criterion_group!(benches, bench_verify, bench_gate, bench_batch_verify);
criterion_main!(benches);
