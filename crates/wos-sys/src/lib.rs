use pyo3::exceptions::PyRuntimeError;
use pyo3::prelude::*;
use pyo3::types::PyAny;

fn to_py_json(py: Python<'_>, value: &impl serde::Serialize) -> PyResult<Py<PyAny>> {
    let json_str = serde_json::to_string(value)
        .map_err(|e| PyRuntimeError::new_err(format!("JSON serialization error: {e}")))?;
    let json_mod = py.import("json")?;
    let parsed = json_mod.call_method1("loads", (json_str,))?;
    Ok(parsed.unbind())
}

/// Scans all host hardware and bound Linux kernel drivers from `/sys` and `/proc`.
#[pyfunction]
fn scan_hardware(py: Python<'_>) -> PyResult<Py<PyAny>> {
    let manifest = wos_hw::scan_all();
    to_py_json(py, &manifest)
}

/// Returns detected GPUs and NVIDIA/CUDA driver readiness.
#[pyfunction]
fn get_gpus(py: Python<'_>) -> PyResult<Py<PyAny>> {
    let manifest = wos_hw::scan_all();
    to_py_json(py, &manifest.gpus)
}

/// Returns detected USB/UART serial ports (e.g. ESP32 /dev/ttyACM* /dev/ttyUSB*) and drivers.
#[pyfunction]
fn get_serial_devices(py: Python<'_>) -> PyResult<Py<PyAny>> {
    let manifest = wos_hw::scan_all();
    to_py_json(py, &manifest.serial_devices)
}

/// Returns detected audio cards and bound ALSA/sound drivers.
#[pyfunction]
fn get_audio_devices(py: Python<'_>) -> PyResult<Py<PyAny>> {
    let manifest = wos_hw::scan_all();
    to_py_json(py, &manifest.audio_devices)
}

/// Returns detected network interfaces and bound drivers.
#[pyfunction]
fn get_network_interfaces(py: Python<'_>) -> PyResult<Py<PyAny>> {
    let manifest = wos_hw::scan_all();
    to_py_json(py, &manifest.network_interfaces)
}

/// Returns the list of unique active Linux kernel drivers bound to hardware.
#[pyfunction]
fn get_active_drivers() -> Vec<String> {
    wos_hw::scan_all().readiness.active_drivers
}

/// Returns readiness flags for Wisrovi workloads (`mlops_gpu_ready`, `audio_dsp_ready`, `iot_serial_ready`, `network_ready`).
#[pyfunction]
fn get_readiness(py: Python<'_>) -> PyResult<Py<PyAny>> {
    let manifest = wos_hw::scan_all();
    to_py_json(py, &manifest.readiness)
}

/// wos_sys: Native Rust hardware & driver discovery module for Python 3.15.3.
#[pymodule]
fn wos_sys(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    m.add_function(wrap_pyfunction!(scan_hardware, m)?)?;
    m.add_function(wrap_pyfunction!(get_gpus, m)?)?;
    m.add_function(wrap_pyfunction!(get_serial_devices, m)?)?;
    m.add_function(wrap_pyfunction!(get_audio_devices, m)?)?;
    m.add_function(wrap_pyfunction!(get_network_interfaces, m)?)?;
    m.add_function(wrap_pyfunction!(get_active_drivers, m)?)?;
    m.add_function(wrap_pyfunction!(get_readiness, m)?)?;
    Ok(())
}
