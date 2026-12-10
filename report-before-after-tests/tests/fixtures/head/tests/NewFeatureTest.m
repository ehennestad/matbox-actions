function tests = NewFeatureTest
    tests = functiontests(localfunctions);
end

function testFeature(testCase)
    verifyTrue(testCase, newFeature())
end
