from __future__ import annotations

import math
import sys
from collections.abc import Iterable

import build_data
import hw3
from data import CountyDemographics


FIELDS = {
    'Education': {"Bachelor's Degree or Higher", 'High School or Higher'},
    'Ethnicities': {'American Indian and Alaska Native Alone', 'Asian Alone',
                    'Black Alone', 'Hispanic or Latino',
                    'Native Hawaiian and Other Pacific Islander Alone',
                    'Two or More Races', 'White Alone',
                    'White Alone, not Hispanic or Latino'},
    'Income': {'Persons Below Poverty Level'},
}
COUNTS = {'display': 0, 'filter-state': 1, 'filter-gt': 2, 'filter-lt': 2,
          'population-total': 0, 'population': 1, 'percent': 1}


# purpose: validate a field and separate its category and dictionary key
# input: the full field name
# output: the category and key
def split_field(field: str) -> tuple[str, str]:
    category, separator, key = field.partition('.')
    if not separator or category not in FIELDS or key not in FIELDS[category]:
        raise ValueError('unsupported field: ' + field)
    return category, key


# purpose: parse and validate one operation, preserving spaces within fields
# input: a line from an operations file
# output: the operation name and validated arguments, or None for a blank line
def parse_operation(line: str) -> tuple[str, list[str | float]] | None:
    if not line.strip():
        return None
    parts = [part.strip() for part in line.split(':')]
    name = parts[0]
    if name not in COUNTS:
        raise ValueError('unknown operation: ' + name)
    if len(parts) - 1 != COUNTS[name]:
        raise ValueError('incorrect argument count for ' + name)
    args: list[str | float] = list(parts[1:])
    if name == 'filter-state' and not args[0]:
        raise ValueError('missing state abbreviation')
    if name in ('filter-gt', 'filter-lt', 'population', 'percent'):
        split_field(args[0])
    if name in ('filter-gt', 'filter-lt'):
        number = args[1]
        try:
            args[1] = float(number)
            if not math.isfinite(args[1]):
                raise ValueError
        except ValueError:
            raise ValueError('invalid number: ' + number) from None
    return name, args


# purpose: apply a strict numeric filter using the Project 3 functions
# input: counties, a validated field, threshold, and comparison direction
# output: matching counties
def filter_field(counties: list[CountyDemographics], field: str,
                 threshold: float, greater: bool) -> list[CountyDemographics]:
    category, key = split_field(field)
    if category == 'Education':
        function = hw3.education_greater_than if greater else hw3.education_less_than
        return function(counties, key, threshold)
    if category == 'Ethnicities':
        function = hw3.ethnicity_greater_than if greater else hw3.ethnicity_less_than
        return function(counties, key, threshold)
    function = (hw3.below_poverty_level_greater_than if greater
                else hw3.below_poverty_level_less_than)
    return function(counties, threshold)


# purpose: estimate the population represented by a percentage field
# input: counties and a validated field
# output: estimated population
def population_field(counties: list[CountyDemographics], field: str) -> float:
    category, key = split_field(field)
    if category == 'Education':
        return hw3.population_by_education(counties, key)
    if category == 'Ethnicities':
        return hw3.population_by_ethnicity(counties, key)
    return hw3.population_below_poverty_level(counties)


# purpose: calculate a population-weighted percentage
# input: counties and a validated field
# output: percentage, or an error if the total population is zero
def percent_field(counties: list[CountyDemographics], field: str) -> float:
    split_field(field)
    total = hw3.population_total(counties)
    if total == 0:
        raise ValueError('percentage is undefined when total population is zero')
    return population_field(counties, field) / total * 100


# purpose: process all lines while keeping the current selection after errors
# input: operations lines and initial county list
# output: the final selected counties
def process_operations(lines: Iterable[str], counties: list[CountyDemographics]
                       ) -> list[CountyDemographics]:
    current = counties
    for number, line in enumerate(lines, 1):
        try:
            operation = parse_operation(line)
            if operation is None:
                continue
            name, args = operation
            if name == 'display':
                for county in current:
                    print(county)
            elif name == 'filter-state':
                current = hw3.filter_by_state(current, args[0])
                print(f'Filter: state == {args[0]} ({len(current)} entries)')
            elif name in ('filter-gt', 'filter-lt'):
                current = filter_field(current, args[0], args[1], name == 'filter-gt')
                print(f'Filter: {args[0]} {name[7:]} {args[1]} ({len(current)} entries)')
            elif name == 'population-total':
                print(f'2014 population: {hw3.population_total(current)}')
            elif name == 'population':
                print(f'2014 {args[0]} population: {population_field(current, args[0])}')
            elif name == 'percent':
                print(f'2014 {args[0]} percentage: {percent_field(current, args[0])}')
        except ValueError as error:
            print(f'Error on line {number}: {error}')
    return current


# purpose: load the data and run the operations file supplied on the command line
# input: no parameters; the file path is read from sys.argv
# output: no return value; results and errors are printed
def main() -> None:
    if len(sys.argv) != 2:
        print('Error: expected exactly one operations file argument', file=sys.stderr)
        sys.exit(1)
    try:
        with open(sys.argv[1]) as operations:
            counties = build_data.get_data()
            print(f'Initial number of counties: {len(counties)}')
            process_operations(operations, counties)
    except OSError as error:
        print(f'Error opening operations file: {error}', file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
