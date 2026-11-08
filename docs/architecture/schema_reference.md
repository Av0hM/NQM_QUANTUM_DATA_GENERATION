# Actual Arrow schema reference

Generated from `dataset_schema(2)` and `(3)` without changing the package. Nullability reflects the schema; semantic constraints additionally live in `validate_record`.

## 2Q

| Field | Arrow type | Nullable |
|---|---|---|
| `sample_id` | `string` | True |
| `run_id` | `string` | True |
| `generator_engine` | `string` | True |
| `generator_version` | `string` | True |
| `configuration_hash` | `string` | True |
| `software_version` | `string` | True |
| `schema_version` | `string` | True |
| `observable_ordering_version` | `string` | True |
| `sample_index` | `uint64` | True |
| `attempt_index` | `int32` | True |
| `master_seed` | `uint64` | True |
| `n_qubits` | `int8` | True |
| `initial_pauli_labels` | `fixed_size_list<item: string>[2]` | True |
| `initial_preparation` | `list<item: struct<name: string, angle: double, target: int8, num_qubits: int8, control: int8>>` | True |
| `basis_adaptation` | `list<item: struct<name: string, angle: double, target: int8, num_qubits: int8, control: int8>>` | True |
| `ordered_gate_sequence` | `list<item: struct<name: string, angle: double, target: int8, num_qubits: int8, control: int8>>` | True |
| `logical_circuit_depth` | `int64` | True |
| `local_gate_count` | `int64` | True |
| `controlled_gate_count` | `int64` | True |
| `interaction_edges` | `list<item: fixed_size_list<item: int8>[2]>` | True |
| `topology_group` | `string` | True |
| `preparation_family` | `string` | True |
| `angle_distribution_id` | `string` | True |
| `target_slocc_class` | `string` | True |
| `verified_slocc_class` | `string` | True |
| `classifier_version` | `string` | True |
| `validation_status` | `string` | True |
| `certificate_type` | `string` | True |
| `certificate_version` | `string` | True |
| `certificate_validation_status` | `string` | True |
| `split` | `string` | True |
| `state_group_id` | `string` | True |
| `split_group_key` | `string` | True |
| `concurrence` | `double` | True |
| `three_tangle` | `double` | True |
| `schmidt_singular_values` | `list<item: fixed_size_list<item: double>[2]>` | True |
| `pauli_expectations` | `fixed_size_list<item: double>[15]` | True |
| `sampling_json` | `string` | True |
| `classification_json` | `string` | True |
| `certificate_json` | `string` | True |
| `pauli_validation_json` | `string` | True |
| `source_record_json` | `string` | True |
| `split_policy_json` | `string` | True |

Schema metadata:

```json
{
  "schema_version": "slocc_dataset_v1",
  "pauli_specification": "{\"labels\":[\"IX\",\"IY\",\"IZ\",\"XI\",\"XX\",\"XY\",\"XZ\",\"YI\",\"YX\",\"YY\",\"YZ\",\"ZI\",\"ZX\",\"ZY\",\"ZZ\"],\"n_qubits\":2,\"ordering_version\":\"pauli_IXYZ_lexicographic_no_identity_v1\"}"
}
```

## 3Q

| Field | Arrow type | Nullable |
|---|---|---|
| `sample_id` | `string` | True |
| `run_id` | `string` | True |
| `generator_engine` | `string` | True |
| `generator_version` | `string` | True |
| `configuration_hash` | `string` | True |
| `software_version` | `string` | True |
| `schema_version` | `string` | True |
| `observable_ordering_version` | `string` | True |
| `sample_index` | `uint64` | True |
| `attempt_index` | `int32` | True |
| `master_seed` | `uint64` | True |
| `n_qubits` | `int8` | True |
| `initial_pauli_labels` | `fixed_size_list<item: string>[3]` | True |
| `initial_preparation` | `list<item: struct<name: string, angle: double, target: int8, num_qubits: int8, control: int8>>` | True |
| `basis_adaptation` | `list<item: struct<name: string, angle: double, target: int8, num_qubits: int8, control: int8>>` | True |
| `ordered_gate_sequence` | `list<item: struct<name: string, angle: double, target: int8, num_qubits: int8, control: int8>>` | True |
| `logical_circuit_depth` | `int64` | True |
| `local_gate_count` | `int64` | True |
| `controlled_gate_count` | `int64` | True |
| `interaction_edges` | `list<item: fixed_size_list<item: int8>[2]>` | True |
| `topology_group` | `string` | True |
| `preparation_family` | `string` | True |
| `angle_distribution_id` | `string` | True |
| `target_slocc_class` | `string` | True |
| `verified_slocc_class` | `string` | True |
| `classifier_version` | `string` | True |
| `validation_status` | `string` | True |
| `certificate_type` | `string` | True |
| `certificate_version` | `string` | True |
| `certificate_validation_status` | `string` | True |
| `split` | `string` | True |
| `state_group_id` | `string` | True |
| `split_group_key` | `string` | True |
| `concurrence` | `double` | True |
| `three_tangle` | `double` | True |
| `schmidt_singular_values` | `list<item: fixed_size_list<item: double>[2]>` | True |
| `pauli_expectations` | `fixed_size_list<item: double>[63]` | True |
| `sampling_json` | `string` | True |
| `classification_json` | `string` | True |
| `certificate_json` | `string` | True |
| `pauli_validation_json` | `string` | True |
| `source_record_json` | `string` | True |
| `split_policy_json` | `string` | True |

Schema metadata:

```json
{
  "schema_version": "slocc_dataset_v1",
  "pauli_specification": "{\"labels\":[\"IIX\",\"IIY\",\"IIZ\",\"IXI\",\"IXX\",\"IXY\",\"IXZ\",\"IYI\",\"IYX\",\"IYY\",\"IYZ\",\"IZI\",\"IZX\",\"IZY\",\"IZZ\",\"XII\",\"XIX\",\"XIY\",\"XIZ\",\"XXI\",\"XXX\",\"XXY\",\"XXZ\",\"XYI\",\"XYX\",\"XYY\",\"XYZ\",\"XZI\",\"XZX\",\"XZY\",\"XZZ\",\"YII\",\"YIX\",\"YIY\",\"YIZ\",\"YXI\",\"YXX\",\"YXY\",\"YXZ\",\"YYI\",\"YYX\",\"YYY\",\"YYZ\",\"YZI\",\"YZX\",\"YZY\",\"YZZ\",\"ZII\",\"ZIX\",\"ZIY\",\"ZIZ\",\"ZXI\",\"ZXX\",\"ZXY\",\"ZXZ\",\"ZYI\",\"ZYX\",\"ZYY\",\"ZYZ\",\"ZZI\",\"ZZX\",\"ZZY\",\"ZZZ\"],\"n_qubits\":3,\"ordering_version\":\"pauli_IXYZ_lexicographic_no_identity_v1\"}"
}
```

