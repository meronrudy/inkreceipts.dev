use std::path::PathBuf;

use inkreceipts_host::{compare_json, demo_json, doctor_json, gate_json, verify_json, HostError};
use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;

fn map_error(err: HostError) -> PyErr {
    PyValueError::new_err(err.message)
}

#[pyfunction]
#[pyo3(signature = (out_dir=None))]
fn demo(out_dir: Option<&str>) -> PyResult<String> {
    demo_json(out_dir.map(PathBuf::from).as_deref()).map_err(map_error)
}

#[pyfunction]
#[pyo3(signature = (request_json, out_dir=None))]
fn gate(request_json: &str, out_dir: Option<&str>) -> PyResult<String> {
    gate_json(request_json, out_dir.map(PathBuf::from).as_deref()).map_err(map_error)
}

#[pyfunction]
fn verify(receipt_json: &str) -> PyResult<String> {
    verify_json(receipt_json).map_err(map_error)
}

#[pyfunction]
fn compare(left_receipt_json: &str, right_receipt_json: &str) -> PyResult<String> {
    compare_json(left_receipt_json, right_receipt_json).map_err(map_error)
}

#[pyfunction]
fn doctor() -> PyResult<String> {
    doctor_json().map_err(map_error)
}

#[pymodule]
fn _inkcore(_py: Python<'_>, module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(demo, module)?)?;
    module.add_function(wrap_pyfunction!(gate, module)?)?;
    module.add_function(wrap_pyfunction!(verify, module)?)?;
    module.add_function(wrap_pyfunction!(compare, module)?)?;
    module.add_function(wrap_pyfunction!(doctor, module)?)?;
    Ok(())
}
