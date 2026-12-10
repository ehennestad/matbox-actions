classdef ParserTest < matlab.unittest.TestCase
    methods (Test)
        function testParsesNumber(testCase)
            testCase.verifyEqual(parse("1"), 1)
        end

        function testParsesEmpty(testCase)
            % Empty input gives an empty double
            testCase.verifyEqual(parse(""), double.empty)
        end

        function testParsesNegative(testCase)
            value = parse("-3");
            testCase.log(sprintf("parse(""-3"") = %g", value))
            testCase.verifyEqual(value, -3)
        end

        function testParsesHex(testCase)
            testCase.verifyEqual(parse("0x10"), 16)
        end
    end
end
