import contextlib
import io
import unittest

import hw4
from hw3_tests import reduced_data


class TestOperations(unittest.TestCase):
    def test_split_field_valid(self):
        self.assertEqual(hw4.split_field('Education.High School or Higher'),
                         ('Education', 'High School or Higher'))

    def test_split_field_invalid(self):
        with self.assertRaises(ValueError):
            hw4.split_field('education.High School or Higher')

    def test_parse_blank_and_spaces(self):
        self.assertEqual(hw4.parse_operation('  \n'), None)
        self.assertEqual(hw4.parse_operation(' filter-gt : Education.High School or Higher : 80 '),
                         ('filter-gt', ['Education.High School or Higher', 80.0]))

    def test_parse_errors(self):
        for line in ('bad', 'display:extra', 'filter-state: ',
                     'percent:nope', 'filter-lt:Education.High School or Higher:no',
                     'filter-lt:Education.High School or Higher:nan'):
            with self.subTest(line=line), self.assertRaises(ValueError):
                hw4.parse_operation(line)

    def test_filter_strict_and_chained(self):
        field = "Education.Bachelor's Degree or Higher"
        greater = hw4.filter_field(reduced_data, field, 31.5, True)
        self.assertEqual([c.county for c in greater], ['Yolo County'])
        lesser = hw4.filter_field(greater, field, 37.9, False)
        self.assertEqual(lesser, [])

    def test_filter_other_categories(self):
        self.assertEqual(len(hw4.filter_field(reduced_data, 'Ethnicities.Asian Alone', 10, True)), 1)
        self.assertEqual(len(hw4.filter_field(reduced_data, 'Income.Persons Below Poverty Level', 12, False)), 1)

    def test_population_fields(self):
        self.assertAlmostEqual(hw4.population_field(reduced_data[2:3], 'Education.High School or Higher'), 279083 * .896)
        self.assertAlmostEqual(hw4.population_field(reduced_data[2:3], 'Ethnicities.Asian Alone'), 10605.154)
        self.assertEqual(hw4.population_field([], 'Income.Persons Below Poverty Level'), 0)

    def test_population_invalid(self):
        with self.assertRaises(ValueError):
            hw4.population_field([], 'Income.invalid')

    def test_percent_weighted(self):
        expected = (279083 * 14.3 + 207590 * 19.1) / (279083 + 207590)
        self.assertAlmostEqual(hw4.percent_field(reduced_data[2:4], 'Income.Persons Below Poverty Level'), expected)

    def test_percent_zero(self):
        with self.assertRaises(ValueError):
            hw4.percent_field([], 'Income.Persons Below Poverty Level')

    def test_process_errors_and_blank(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = hw4.process_operations(['\n', 'filter-state:CA\n', 'filter-lt:nope:2\n',
                                             'population-total\n'], reduced_data)
        self.assertEqual(len(result), 2)
        self.assertIn('Error on line 3', output.getvalue())
        self.assertIn('2014 population: 486673', output.getvalue())

    def test_process_empty_then_continue(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            result = hw4.process_operations(['filter-state:ZZ', 'percent:Income.Persons Below Poverty Level',
                                             'population-total'], reduced_data)
        self.assertEqual(result, [])
        self.assertIn('undefined', output.getvalue())
        self.assertIn('2014 population: 0', output.getvalue())

    def test_population_and_percent_labels(self):
        output = io.StringIO()
        field = 'Income.Persons Below Poverty Level'
        with contextlib.redirect_stdout(output):
            hw4.process_operations([f'population:{field}', f'percent:{field}'],
                                   reduced_data[:1])
        self.assertIn(f'2014 {field} population:', output.getvalue())
        self.assertIn(f'2014 {field} percentage:', output.getvalue())


if __name__ == '__main__':
    unittest.main()
