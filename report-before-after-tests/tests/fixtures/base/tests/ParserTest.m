classdef ParserTest < matlab.unittest.TestCase
    methods (Test)
        function testParsesNumber(testCase)
            testCase.verifyEqual(parse("1"), 1)
        end

        function testParsesEmpty(testCase)
            testCase.verifyEmpty(parse(""))
        end
    end
end
