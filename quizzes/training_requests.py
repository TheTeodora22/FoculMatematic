"""Training request decoding and evaluation shared by HTML and JSON views."""
import json
from .models import Question
from .public_config import config, translate_matches
from .mode_services import (
    submit_column_subtraction_answer,
    submit_error_spotting_answer,
    submit_input_output_answer,
    submit_factor_builder_answer,
    submit_factor_error_answer,
    submit_factor_match_answer,
    submit_missing_digits_answer,
    submit_training_answer,
    submit_parentheses_answer,
    submit_column_division_answer,
    submit_division_relation_answer,
    submit_operation_chain_answer,
    submit_division_table_answer,
    submit_numeric_input_answer,
    submit_power_values_answer,
    submit_power_match_answer,
    submit_power_rule_chain_answer,
    submit_power_compare_answer,
    submit_power_order_answer,
    submit_base_values_answer,
    submit_base_match_answer,
    submit_base_error_answer,
    submit_unit_reduction_answer,
    submit_comparison_method_answer,
    submit_figurative_method_answer,
    submit_reverse_method_answer,
    submit_false_hypothesis_method_answer,
    submit_geometry_canvas_answer,
    submit_vector_workbench_answer,
    submit_operation_sequence_answer,
    submit_operation_workbench_answer,
    submit_divisibility_values_answer,
    submit_divisibility_select_answer,
    submit_divisibility_sort_answer,
    submit_divisibility_error_answer,
    submit_criteria_table_answer,
    submit_prime_workbench_answer,
    submit_decimal_workbench_answer,
    submit_statistics_chart_answer,
    submit_algebra_workbench_answer,
    submit_fraction_visual_answer,
    submit_fraction_domino_answer,
    submit_fraction_compare_answer,
    submit_fraction_axis_answer,
    submit_gcd_workbench_answer,
    submit_fraction_scale_answer,
    submit_fraction_reduce_path_answer,
    submit_lcm_workbench_answer,
    submit_common_denominator_answer,
    submit_fraction_product_answer,
    submit_fraction_division_answer,
    submit_fraction_power_answer,
    submit_fraction_percent_answer,
)

def submit_training_request(user, question, post_data):
    data = post_data.copy()
    if 'values' in data:
        data['values'] = json.dumps(translate_matches(question, json.loads(data['values'])))
    result = _evaluate_training_request(user, question, data)
    if result.get('is_correct'):
        result['solvedInteractive'] = config(question, solved=True)
    return result


def _evaluate_training_request(user, question, post_data):
    if question.question_type == Question.TYPE_VECTOR_WORKBENCH:
        return submit_vector_workbench_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type in {
        Question.TYPE_PARENTHESES_DRAG,
        Question.TYPE_PARENTHESES_TARGET,
    }:
        return submit_parentheses_answer(
            user,
            question,
            int(post_data.get("open_index", "")),
            int(post_data.get("close_index", "")),
        )
    if question.question_type in {
        Question.TYPE_COLUMN_SUBTRACTION,
        Question.TYPE_COLUMN_ADDITION,
        Question.TYPE_COLUMN_MULTIPLICATION,
    }:
        return submit_column_subtraction_answer(
            user,
            question,
            post_data.get("result_digits", ""),
            json.loads(post_data.get("borrow_columns", "[]")),
        )
    if question.question_type == Question.TYPE_MISSING_DIGITS:
        return submit_missing_digits_answer(
            user,
            question,
            json.loads(post_data.get("values", "{}")),
        )
    if question.question_type == Question.TYPE_ERROR_SPOTTING:
        return submit_error_spotting_answer(
            user,
            question,
            int(post_data.get("selected_column", "")),
        )
    if question.question_type == Question.TYPE_INPUT_OUTPUT:
        return submit_input_output_answer(
            user,
            question,
            json.loads(post_data.get("values", "{}")),
        )
    if question.question_type == Question.TYPE_COLUMN_DIVISION:
        return submit_column_division_answer(
            user, question, post_data.get("quotient", ""), json.loads(post_data.get("remainders", "[]"))
        )
    if question.question_type == Question.TYPE_DIVISION_RELATION:
        return submit_division_relation_answer(user, question, post_data.get("value", ""))
    if question.question_type == Question.TYPE_OPERATION_CHAIN:
        return submit_operation_chain_answer(user, question, json.loads(post_data.get("values", "[]")))
    if question.question_type == Question.TYPE_DIVISION_TABLE:
        return submit_division_table_answer(user, question, json.loads(post_data.get("values", "{}")))
    if question.question_type == Question.TYPE_NUMERIC_INPUT:
        return submit_numeric_input_answer(user, question, post_data.get("value", ""))
    if question.question_type == Question.TYPE_FACTOR_BUILDER:
        return submit_factor_builder_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_FACTOR_ERROR:
        return submit_factor_error_answer(
            user, question, int(post_data.get("selected_step", ""))
        )
    if question.question_type == Question.TYPE_FACTOR_MATCH:
        return submit_factor_match_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type in {
        Question.TYPE_POWER_BUILDER,
        Question.TYPE_POWER_TABLE,
        Question.TYPE_POWER_CYCLE,
        Question.TYPE_POWER_SQUARE,
    }:
        return submit_power_values_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_POWER_MATCH:
        return submit_power_match_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_POWER_RULE_CHAIN:
        return submit_power_rule_chain_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_POWER_COMPARE:
        return submit_power_compare_answer(user, question, post_data.get("relation", ""))
    if question.question_type == Question.TYPE_POWER_ORDER:
        return submit_power_order_answer(
            user, question, json.loads(post_data.get("order", "[]"))
        )
    if question.question_type in {Question.TYPE_BASE_VALUES, Question.TYPE_BINARY_TOGGLE}:
        return submit_base_values_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_BASE_MATCH:
        return submit_base_match_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_BASE_ERROR:
        return submit_base_error_answer(
            user, question, int(post_data.get("selected_step", ""))
        )
    if question.question_type == Question.TYPE_UNIT_REDUCTION:
        return submit_unit_reduction_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_COMPARISON_METHOD:
        return submit_comparison_method_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_FIGURATIVE_METHOD:
        return submit_figurative_method_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_REVERSE_METHOD:
        return submit_reverse_method_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_FALSE_HYPOTHESIS_METHOD:
        return submit_false_hypothesis_method_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_GEOMETRY_CANVAS:
        return submit_geometry_canvas_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_OPERATION_SEQUENCE:
        return submit_operation_sequence_answer(
            user, question, json.loads(post_data.get("order", "[]"))
        )
    if question.question_type == Question.TYPE_OPERATION_WORKBENCH:
        return submit_operation_workbench_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_DIVISIBILITY_VALUES:
        return submit_divisibility_values_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_DIVISIBILITY_SELECT:
        return submit_divisibility_select_answer(
            user, question, json.loads(post_data.get("selected_ids", "[]"))
        )
    if question.question_type == Question.TYPE_DIVISIBILITY_SORT:
        return submit_divisibility_sort_answer(
            user, question, json.loads(post_data.get("placements", "{}"))
        )
    if question.question_type == Question.TYPE_DIVISIBILITY_ERROR:
        return submit_divisibility_error_answer(
            user, question, int(post_data.get("selected_step", ""))
        )
    if question.question_type == Question.TYPE_CRITERIA_TABLE:
        return submit_criteria_table_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_PRIME_WORKBENCH:
        return submit_prime_workbench_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_DECIMAL_WORKBENCH:
        return submit_decimal_workbench_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_STATISTICS_CHART:
        return submit_statistics_chart_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_ALGEBRA_WORKBENCH:
        return submit_algebra_workbench_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_FRACTION_VISUAL:
        return submit_fraction_visual_answer(
            user, question, json.loads(post_data.get("values", "{}"))
        )
    if question.question_type == Question.TYPE_FRACTION_DOMINO:
        return submit_fraction_domino_answer(
            user, question, json.loads(post_data.get("order", "[]"))
        )
    if question.question_type == Question.TYPE_FRACTION_COMPARE:
        return submit_fraction_compare_answer(
            user,
            question,
            post_data.get("relation", ""),
            json.loads(post_data.get("order", "[]")),
        )
    if question.question_type == Question.TYPE_FRACTION_AXIS:
        return submit_fraction_axis_answer(
            user, question, int(post_data.get("selected_tick", ""))
        )
    if question.question_type == Question.TYPE_GCD_WORKBENCH:
        return submit_gcd_workbench_answer(user, question, json.loads(post_data.get("values", "{}")))
    if question.question_type == Question.TYPE_FRACTION_SCALE:
        return submit_fraction_scale_answer(user, question, json.loads(post_data.get("values", "{}")))
    if question.question_type == Question.TYPE_FRACTION_REDUCE_PATH:
        return submit_fraction_reduce_path_answer(user, question, json.loads(post_data.get("values", "{}")))
    if question.question_type == Question.TYPE_LCM_WORKBENCH:
        return submit_lcm_workbench_answer(user, question, json.loads(post_data.get("values", "{}")))
    if question.question_type == Question.TYPE_COMMON_DENOMINATOR:
        return submit_common_denominator_answer(user, question, json.loads(post_data.get("values", "{}")))
    if question.question_type == Question.TYPE_FRACTION_PRODUCT:
        return submit_fraction_product_answer(user, question, json.loads(post_data.get("values", "{}")))
    if question.question_type == Question.TYPE_FRACTION_DIVISION:
        return submit_fraction_division_answer(user, question, json.loads(post_data.get("values", "{}")))
    if question.question_type == Question.TYPE_FRACTION_POWER:
        return submit_fraction_power_answer(user, question, json.loads(post_data.get("values", "{}")))
    if question.question_type == Question.TYPE_FRACTION_PERCENT:
        return submit_fraction_percent_answer(user, question, json.loads(post_data.get("values", "{}")))
    return submit_training_answer(
        user,
        question,
        int(post_data.get("option_id", "")),
    )
