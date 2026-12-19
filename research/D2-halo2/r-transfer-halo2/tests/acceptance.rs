//! cargo test --release --offline : witness-level acceptance suite (MockProver) on the honest
//! circuit, plus the required mutation check (mutant without C6 output range check).
use r_transfer_halo2::{checks::run_suite, circuit::mutant, harness::build_scenario};

#[test]
fn honest_circuit_passes_the_suite() {
    let s = build_scenario(&[0u8; 32], 20261216);
    let res = run_suite::<{ mutant::NONE }>(&s);
    let bad: Vec<_> = res.iter().filter(|o| !o.pass()).map(|o| o.id.clone()).collect();
    assert!(bad.is_empty(), "unexpected outcomes: {bad:?}");
    assert!(res.len() >= 45);
}

#[test]
fn suite_detects_missing_output_range_check() {
    let s = build_scenario(&[0u8; 32], 20261216);
    let res = run_suite::<{ mutant::NO_C6_RANGE_OUT }>(&s);
    let killers: Vec<_> = res.iter().filter(|o| !o.pass()).map(|o| o.id.clone()).collect();
    assert_eq!(killers, vec!["N1".to_string()], "the wrap test must be the one that fails");
}
